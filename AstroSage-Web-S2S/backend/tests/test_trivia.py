import asyncio
import tempfile
import time
import unittest
from types import SimpleNamespace
from trivia.bank import TriviaBank, parse_answer, validate
from trivia.session import TriviaSession

class BankTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.bank=TriviaBank(self.tmp.name)
    def tearDown(self): self.bank.db.close(); self.tmp.cleanup()
    def test_unique_and_persistent_history(self):
        count=len(self.bank.all()); ids=[]
        for _ in range(count):
            q=self.bank.take('visitor-one'); self.assertTrue(validate(q)); ids.append(q['id'])
        self.assertEqual(len(ids),len(set(ids))); self.assertIsNone(self.bank.take('visitor-one'))
        self.bank.db.close(); self.bank=TriviaBank(self.tmp.name)
        self.assertIsNone(self.bank.take('visitor-one'))
        self.assertIsNotNone(self.bank.take('visitor-two'))
    def test_duplicate_and_invalid_question_rejected(self):
        q=self.bank.all()[0]; self.assertFalse(self.bank.add(q))
        self.assertFalse(validate(dict(q,correct_index=True)))
        self.assertFalse(validate(dict(q,options=['same']*4)))
    def test_voice_parser(self):
        options=['Hydrogen','Helium','Carbon','Oxygen']
        for phrase,index in [('option 1',0),('Option one.',0),('option two',1),('choice 3',2),('number four',3),('I choose option two',1),('Helium',1)]:
            self.assertEqual(parse_answer(phrase,options),index,phrase)
        for phrase in ('option one or two','I do not choose option one','option five','some noise'):
            self.assertIsNone(parse_answer(phrase,options),phrase)
    def test_score_is_idempotent(self):
        q=self.bank.take('visitor-one')
        res1=self.bank.record('visitor-one',q,True,time_left=10.0)
        self.assertEqual(res1['score'],1); self.assertEqual(res1['total'],1)
        self.assertGreater(res1['points'],0); self.assertEqual(res1['streak'],1)
        res2=self.bank.record('visitor-one',q,False,time_left=0.0)
        self.assertEqual(res2['score'],1); self.assertEqual(res2['total'],1)
        self.assertEqual(res2['points'],res1['points'])

    def test_difficulty_filtering(self):
        for diff in ('easy','medium','hard'):
            q=self.bank.take(f'visitor-{diff}',difficulty=diff)
            self.assertIsNotNone(q)
            self.assertEqual(q['difficulty'],diff)
        avail_easy=self.bank.available('fresh-user',difficulty='easy')
        self.assertTrue(all(q['difficulty']=='easy' for q in avail_easy))

    def test_streak_and_scoring(self):
        q1=self.bank.take('streak-user',difficulty='easy')
        r1=self.bank.record('streak-user',q1,True,time_left=5.0)
        self.assertEqual(r1['streak'],1); self.assertEqual(r1['points'],150) # 100 base + 50 speed

        q2=self.bank.take('streak-user',difficulty='medium')
        r2=self.bank.record('streak-user',q2,True,time_left=0.0)
        self.assertEqual(r2['streak'],2); self.assertEqual(r2['points'],300) # 150 + 150 base

        q3=self.bank.take('streak-user',difficulty='hard')
        r3=self.bank.record('streak-user',q3,True,time_left=0.0)
        # Streak 3 gets 1.25x multiplier on 250 = 312 round points
        self.assertEqual(r3['streak'],3); self.assertEqual(r3['best_streak'],3)
        self.assertEqual(r3['points'],612)

        # Wrong answer resets streak to 0, points remain 612
        q4=self.bank.take('streak-user',difficulty='easy')
        r4=self.bank.record('streak-user',q4,False)
        self.assertEqual(r4['streak'],0); self.assertEqual(r4['best_streak'],3)
        self.assertEqual(r4['points'],612); self.assertEqual(r4['score'],3); self.assertEqual(r4['total'],4)

    def test_reset_score(self):
        q=self.bank.take('reset-user')
        self.bank.record('reset-user',q,True,time_left=10.0)
        self.assertEqual(self.bank.stats('reset-user')['total'],1)
        cleared=self.bank.reset_score('reset-user')
        self.assertEqual(cleared['total'],0); self.assertEqual(cleared['points'],0)
        self.assertEqual(cleared['score'],0); self.assertEqual(cleared['streak'],0)

    def test_cu_astrophysics_questions_present_and_take_cu(self):
        cu_questions = [q for q in self.bank.all() if q.get('category') == 'CU Astrophysics']
        self.assertGreaterEqual(len(cu_questions), 6)
        # Check that take_cu always returns a CU Astrophysics question
        for _ in range(4):
            q = self.bank.take_cu('cu-user-test')
            self.assertIsNotNone(q)
            self.assertEqual(q.get('category'), 'CU Astrophysics')

    def test_parse_mode(self):
        from trivia.bank import parse_mode, parse_difficulty
        cases = [
            ('everything', 'everything'),
            ('Everything under the sun', 'everything'),
            ('Everthing under the sun', 'everything'),
            ('everthing under sun', 'everything'),
            ('all cosmos', 'everything'),
            ('our solar system', 'solar-system'),
            ('solar system', 'solar-system'),
            ('the planets', 'solar-system'),
            ('our galaxy', 'galaxy'),
            ('milky way', 'galaxy'),
            ('the galaxy', 'galaxy'),
            ('universe and multiverse', 'universe'),
            ('deep spacetime', 'universe'),
            ('cosmology', 'universe'),
            ('multiverse', 'universe'),
            ('mode 1', 'everything'),
            ('mode 2', 'solar-system'),
            ('mode 3', 'galaxy'),
            ('mode 4', 'universe'),
            ('first mode', 'everything'),
            ('second mode', 'solar-system'),
            ('third mode', 'galaxy'),
            ('fourth mode', 'universe'),
        ]
        for text, expected in cases:
            self.assertEqual(parse_mode(text), expected, f"Failed for text: {text}")

        # Ensure 'everything under the sun' does NOT get parsed as difficulty 'all'
        self.assertIsNone(parse_difficulty('everything under the sun'))
        self.assertIsNone(parse_difficulty('our solar system'))
        self.assertEqual(parse_difficulty('all levels'), 'all')
        self.assertEqual(parse_difficulty('cosmic scholar'), 'expert')

    def test_expert_tier_awards_400_base_points(self):
        q = self.bank.take('expert-score-user', difficulty='expert')
        self.assertIsNotNone(q)
        self.assertEqual(q['difficulty'], 'expert')
        res = self.bank.record('expert-score-user', q, True, time_left=0.0)
        self.assertEqual(res['base_points'], 400)
        self.assertEqual(res['points'], 400)

    def test_all_seeds_validate_and_cover_every_tier_mode_and_cu(self):
        from trivia.bank import question_matches_mode
        from trivia.seeds import questions
        seed_qs = questions()
        for q in seed_qs:
            self.assertTrue(validate(q), f"Seed question failed validate(): {q.get('concept')}")
        self.assertEqual(len(self.bank.all()), len(seed_qs), "No curated seed should be silently dropped during DB load")

        for diff in ('easy', 'medium', 'hard', 'expert'):
            diff_qs = [q for q in self.bank.all() if q.get('difficulty') == diff]
            self.assertGreaterEqual(len(diff_qs), 20, f"Expected >= 20 questions for tier {diff}")
            cu_cnt = sum(1 for q in diff_qs if self.bank.is_cu_question(q))
            self.assertGreaterEqual(cu_cnt, 2, f"Expected >= 2 CU questions for tier {diff}")
            for mode in ('everything', 'solar-system', 'galaxy', 'universe'):
                mode_qs = [q for q in diff_qs if question_matches_mode(q, mode)]
                self.assertGreaterEqual(len(mode_qs), 4, f"Expected >= 4 {diff} questions in mode {mode}")

    def test_curated_sync_updates_existing_sqlite_bank(self):
        with tempfile.TemporaryDirectory() as sync_dir:
            b1 = TriviaBank(sync_dir)
            row = b1.db.execute('SELECT id, body FROM questions LIMIT 1').fetchone()
            qid, body = row
            import json
            stale = json.loads(body)
            stale['question'] = 'Stale outdated wording?'
            stale['visual_url'] = 'https://example.com/stale.jpg'
            b1.db.execute('UPDATE questions SET body=? WHERE id=?', (json.dumps(stale), qid))
            b1.db.commit()
            b1.db.close()

            b2 = TriviaBank(sync_dir)
            refreshed = next(q for q in b2.all() if q.get('concept') == stale['concept'])
            self.assertNotEqual(refreshed['question'], 'Stale outdated wording?')
            self.assertNotEqual(refreshed.get('visual_url'), 'https://example.com/stale.jpg')
            b2.db.close()

    def test_modes_question_bank_and_cu_guarantee(self):
        from trivia.bank import question_matches_mode
        for mode in ('everything', 'solar-system', 'galaxy', 'universe'):
            avail = self.bank.available('fresh-user', mode=mode)
            self.assertGreaterEqual(len(avail), 20, f"Mode {mode} should have at least 20 questions")
            cu_avail = self.bank.available_cu('fresh-user', mode=mode)
            self.assertGreaterEqual(len(cu_avail), 1, f"Mode {mode} must have at least 1 CU question")

            # Check that take(session, mode=mode) yields mode-specific questions with ZERO repeats across 2 full rounds
            seen_ids = set()
            for i in range(12):
                q = self.bank.take(f'test-no-repeat-{mode}', mode=mode, exclude_cu=True)
                if q is None:
                    # If exhausted, take with general fallback
                    q = self.bank.take(f'test-no-repeat-{mode}', mode=mode)
                self.assertIsNotNone(q, f"Mode {mode} ran out of questions unexpectedly at step {i+1}")
                self.assertNotIn(q['id'], seen_ids, f"Duplicate question detected in mode {mode} at step {i+1}: {q['question']}")
                seen_ids.add(q['id'])
                self.assertTrue(question_matches_mode(q, mode), f"Question {q['id']} does not match mode {mode}")


class FakeSocket:
    def __init__(self): self.events=[]; self.audio=[]
    async def send_json(self,d): self.events.append(d)
    async def send_bytes(self,d): self.audio.append(d)
class FakeTTS:
    async def generate_audio(self,text): return b'RIFF-test'

class SessionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.bank=TriviaBank(self.tmp.name); self.ws=FakeSocket()
        self.s=TriviaSession(self.ws,self.bank,FakeTTS(),lambda *args: SimpleNamespace(status='accepted',text='option two'),None,SimpleNamespace(items=[]),'visitor-test',answer_seconds=.12)
        await self.s.next()
        if self.s.task: await self.s.task
    async def asyncTearDown(self):
        await self.s.cancel_tasks(); await self.bank.close(); self.tmp.cleanup()
    async def test_timer_starts_immediately_when_question_narration_off(self):
        ws = FakeSocket()
        s = TriviaSession(ws, self.bank, FakeTTS(), lambda *args: SimpleNamespace(status='accepted', text=''), None, SimpleNamespace(items=[]), 'off-user', answer_seconds=.12, read_questions=False)
        await s.next()
        self.assertEqual(s.phase, 'answering')
        self.assertIsNotNone(s.timer)
        self.assertTrue(any(e['type'] == 'answer_window' for e in ws.events))
        await s.timer
        result = next(e for e in ws.events if e['type'] == 'result')
        self.assertIsNone(result['selected'])
        self.assertTrue(result['explanation'])
        await s.cancel_tasks()

    async def test_timer_only_starts_after_playback_if_narration_enabled(self):
        ws = FakeSocket()
        s = TriviaSession(ws, self.bank, FakeTTS(), lambda *args: SimpleNamespace(status='accepted', text=''), None, SimpleNamespace(items=[]), 'playback-user', answer_seconds=.12, read_questions=True)
        await s.next()
        if s.task: await s.task
        self.assertEqual(s.phase, 'reading')
        self.assertIsNone(s.timer)
        self.assertFalse(any(e['type'] == 'answer_window' for e in ws.events))
        await s.open_answers()
        self.assertEqual(s.phase, 'answering')
        await s.timer
        result = next(e for e in ws.events if e['type'] == 'result')
        self.assertIsNone(result['selected'])
        self.assertTrue(result['explanation'])
        await s.cancel_tasks()

    async def test_correct_wrong_and_stale_answers(self):
        await self.s.open_answers(); await self.s.answer(index=self.s.question['correct_index'])
        if self.s.task: await self.s.task
        self.assertTrue(next(e for e in self.ws.events if e['type']=='result')['correct'])
        await self.s.answer(index=0)
        self.assertEqual(len([e for e in self.ws.events if e['type']=='result']),1)
        old=self.s.question['id']; await self.s.next()
        if self.s.task: await self.s.task
        self.assertNotEqual(old,self.s.question['id']); await self.s.open_answers()
        await self.s.answer(index=(self.s.question['correct_index']+1)%4)
        if self.s.task: await self.s.task
        self.assertFalse([e for e in self.ws.events if e['type']=='result'][-1]['correct'])
    async def test_voice_and_invalid_voice(self):
        await self.s.open_answers(); await self.s.voice(None)
        if self.s.task: await self.s.task
        self.assertEqual(next(e for e in self.ws.events if e['type']=='result')['selected'],1)
    async def test_invalid_answer_does_not_reset_timer(self):
        await self.s.open_answers(); deadline=self.s.deadline
        await self.s.answer(text='option one or two')
        self.assertEqual(self.s.deadline,deadline); self.assertEqual(self.s.phase,'answering')
    async def test_paused_disconnect_cancels_work(self):
        await self.s.open_answers(); self.s.phase='paused'; await self.s.cancel_tasks(); await asyncio.sleep(.15)
        self.assertFalse(any(e['type']=='result' for e in self.ws.events))
    async def test_late_answer_is_timeout(self):
        await self.s.open_answers(); self.s.deadline=time.monotonic()-1
        await self.s.answer(index=self.s.question['correct_index'])
        if self.s.task: await self.s.task
        self.assertIsNone(next(e for e in self.ws.events if e['type']=='result')['selected'])
    async def test_set_difficulty_and_score_reset_events(self):
        self.assertEqual(self.s.difficulty,'all')
        self.s.phase='idle'
        self.s.difficulty='hard'
        await self.s.next()
        if self.s.task: await self.s.task
        self.assertEqual(self.s.question['difficulty'],'hard')
        await self.s.open_answers(); await self.s.answer(index=self.s.question['correct_index'])
        if self.s.task: await self.s.task
        stats=self.bank.stats(self.s.session)
        self.assertEqual(stats['total'],1); self.assertEqual(stats['score'],1); self.assertGreater(stats['points'],0)
        reset=self.bank.reset_score(self.s.session)
        self.assertEqual(reset['total'],0); self.assertEqual(reset['points'],0)

    async def test_question_read_aloud_before_countdown_timer_starts(self):
        ws = FakeSocket()
        s = TriviaSession(ws, self.bank, FakeTTS(), lambda *args: SimpleNamespace(status='accepted', text=''), None, SimpleNamespace(items=[]), 'read-first-user', answer_seconds=.12)
        await s.next()
        if s.task:
            await s.task
        # Question narration audio must be sent BEFORE any countdown timer begins
        self.assertGreaterEqual(len(ws.audio), 1)
        self.assertTrue(s.audio_sent)
        self.assertEqual(s.phase, 'reading')
        self.assertIsNone(s.timer)
        self.assertFalse(any(e['type'] == 'answer_window' for e in ws.events))
        q_ev = next(e for e in ws.events if e['type'] == 'question')
        self.assertTrue(q_ev.get('read_questions'))

        # Once audio finishes playing, open_answers starts the countdown timer
        await s.open_answers()
        self.assertEqual(s.phase, 'answering')
        self.assertIsNotNone(s.timer)
        self.assertTrue(any(e['type'] == 'answer_window' for e in ws.events))
        await s.cancel_tasks()

    async def test_question_does_not_read_choices_and_no_explanation_audio(self):
        # Question text should ONLY be the question, no choices appended
        self.assertEqual(self.s.question_text(), self.s.question['question'])
        for opt in self.s.question['options']:
            self.assertNotIn(f"Option 1. {opt}", self.s.question_text())
        # Answering should NOT generate explanation audio
        audio_count_before = len(self.ws.audio)
        await self.s.open_answers()
        await self.s.answer(index=self.s.question['correct_index'])
        self.assertEqual(len(self.ws.audio), audio_count_before)

    async def test_voice_command_selects_difficulty_before_start(self):
        ws=FakeSocket()
        s=TriviaSession(ws,self.bank,FakeTTS(),lambda *args: SimpleNamespace(status='accepted',text='astrophysicist'),None,SimpleNamespace(items=[]),'visitor-setup',answer_seconds=.12)
        self.assertEqual(s.phase,'setup')
        await s.voice(None)
        if s.task: await s.task
        if s.task: await s.task
        self.assertEqual(s.difficulty,'hard')
        self.assertEqual(s.question['difficulty'],'hard')
        self.assertEqual(s.phase,'reading')
        await s.open_answers()
        self.assertEqual(s.phase,'answering')
        self.assertTrue(any(e['type']=='difficulty_selected' for e in ws.events))
        await s.cancel_tasks()

    async def test_round_progression_and_cu_guarantee_and_ten_seconds(self):
        ws = FakeSocket()
        s = TriviaSession(ws, self.bank, FakeTTS(), lambda *args: SimpleNamespace(status='accepted', text=''), None, SimpleNamespace(items=[]), 'round-user')
        self.assertEqual(s.seconds, 10) # 10 second answering timer!
        s.phase = 'idle'

        categories_in_round = []
        for q_idx in range(1, 7):
            await s.next()
            if s.task: await s.task
            self.assertEqual(s.round_number, 1)
            self.assertEqual(s.round_question, q_idx)
            self.assertEqual(s.round_size, 6)
            categories_in_round.append(s.question['category'])
            await s.open_answers()
            await s.answer(index=s.question['correct_index'])
            await s.task

        # Verify that round 1 completed on question 6
        last_result = [e for e in ws.events if e['type'] == 'result'][-1]
        self.assertTrue(last_result['round_complete'])
        self.assertEqual(last_result['round'], 1)
        self.assertEqual(last_result['round_question'], 6)
        self.assertEqual(last_result['round_correct'], 6)

        # Verify that at least one question in round 1 was CU Astrophysics
        self.assertIn('CU Astrophysics', categories_in_round)

        # Advancing to question 7 starts Round 2
        s.phase = 'result'
        await s.next()
        if s.task: await s.task
        self.assertEqual(s.round_number, 2)
        self.assertEqual(s.round_question, 1)
        await s.cancel_tasks()

    async def test_all_four_modes_session_play_and_cu_guarantee(self):
        for mode in ('everything', 'solar-system', 'galaxy', 'universe'):
            ws = FakeSocket()
            s = TriviaSession(ws, self.bank, FakeTTS(), lambda *args: SimpleNamespace(status='accepted', text=''), None, SimpleNamespace(items=[]), f'mode-user-{mode}', mode=mode)
            self.assertEqual(s.mode, mode)
            s.phase = 'idle'

            categories = []
            for q_idx in range(1, 7):
                await s.next()
                if s.task: await s.task
                self.assertEqual(s.round_question, q_idx)
                categories.append(s.question['category'])
                from trivia.bank import question_matches_mode
                self.assertTrue(question_matches_mode(s.question, mode), f"Mode {mode} yielded mismatched question: {s.question}")
                await s.open_answers()
                await s.answer(index=s.question['correct_index'])
                if s.task: await s.task

            # CU Boulder question must be in each mode's round
            self.assertIn('CU Astrophysics', categories, f"Mode {mode} round must include CU Boulder question")
            last_res = [e for e in ws.events if e['type'] == 'result'][-1]
            self.assertTrue(last_res['round_complete'])
            await s.cancel_tasks()

    async def test_session_never_silently_downgrades_chosen_difficulty(self):
        from unittest.mock import patch
        ws = FakeSocket()
        s = TriviaSession(ws, self.bank, FakeTTS(), lambda *args: None, None, SimpleNamespace(items=[]), 'strict-tier-user', mode='solar-system', answer_seconds=.12)
        s.difficulty = 'expert'
        while self.bank.take('strict-tier-user', difficulty='expert', mode='solar-system') is not None:
            pass
        s.phase = 'idle'
        def _no_replenish(*_a, **_kw):
            return 0
        with patch.object(self.bank, 'replenish', side_effect=_no_replenish):
            await s.next(allow_recycle=False)
        self.assertEqual(s.phase, 'empty')
        await s.cancel_tasks()

if __name__=='__main__': unittest.main()
