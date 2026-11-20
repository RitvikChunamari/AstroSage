"""Server-authoritative trivia state; the browser acknowledges actual playback end."""
import asyncio
import json
import logging
import random
import re
import time
import uuid
import numpy as np
from .bank import parse_answer, parse_difficulty, parse_mode
from visuals.library import resolve_space_visual

class TriviaSession:
    def __init__(self,ws,bank,tts,recognize,executor,harvester,session,answer_seconds=10,mode='everything',read_questions=True):
        self.ws,self.bank,self.tts=ws,bank,tts
        self.recognize,self.executor,self.harvester=recognize,executor,harvester
        self.session=session if re.fullmatch(r'[a-zA-Z0-9-]{8,80}',session) else str(uuid.uuid4())
        self.seconds=answer_seconds
        self.mode=mode if mode in ('everything','solar-system','galaxy','universe') else 'everything'
        self.difficulty='all'
        self.read_questions=read_questions
        self.round_size=6
        self.round_number=1
        self.round_question=0
        self.round_correct=0
        self.round_points=0
        self.cu_slot=random.randint(1,6)
        self.phase='setup'; self.question=None; self.deadline=0
        self.task=None; self.timer=None; self.audio_sent=False

    def reset_round(self):
        self.round_number=1
        self.round_question=0
        self.round_correct=0
        self.round_points=0
        self.cu_slot=random.randint(1,6)

    async def send(self,event_type,**data):
        await self.ws.send_json(dict(type=event_type,**data))

    async def cancel_tasks(self):
        tasks=[t for t in (self.task,self.timer) if t and not t.done() and t is not asyncio.current_task()]
        for task in tasks: task.cancel()
        await asyncio.gather(*tasks,return_exceptions=True)
        self.task=self.timer=None

    async def narrate(self,text,kind):
        qid=self.question['id'] if self.question else 'setup'
        try:
            audio=await self.tts.generate_audio(text)
            if not audio: raise RuntimeError('No audio generated')
            await self.send('narration',kind=kind,question_id=qid)
            await self.ws.send_bytes(audio)
            self.audio_sent=True
            await self.send('narration_done',kind=kind,question_id=qid)
        except asyncio.CancelledError: raise
        except Exception:
            logging.getLogger('uvicorn.error').exception('Trivia narration failed')
            self.audio_sent=False
            await self.send('narration_error',kind=kind,question_id=qid,
                            message='Narration is unavailable. Retry it or choose Read silently to continue.')

    async def next(self,allow_recycle=False):
        if self.phase not in ('idle','result','paused','empty','setup'): return
        await self.cancel_tasks()
        self.phase='loading'

        if self.round_question>=self.round_size:
            self.round_number+=1
            self.round_question=1
            self.round_correct=0
            self.round_points=0
            self.cu_slot=random.randint(1,6)
        else:
            self.round_question+=1

        def get_cu_q():
            try:
                if hasattr(self.bank, 'take_cu'):
                    return self.bank.take_cu(self.session, difficulty=self.difficulty, mode=self.mode)
                elif hasattr(self.bank, 'take_cu_question'):
                    return self.bank.take_cu_question(self.session, difficulty=self.difficulty, mode=self.mode)
                return self.bank.take(self.session, difficulty=self.difficulty, mode=self.mode, cu_only=True)
            except Exception as e:
                logging.getLogger('uvicorn.error').warning('Failed to take CU question: %s', e)
                return None

        def get_gen_q():
            try:
                res = self.bank.take(self.session, difficulty=self.difficulty, mode=self.mode, exclude_cu=True, exclude_category='CU Astrophysics')
                if not res:
                    res = self.bank.take(self.session, difficulty=self.difficulty, mode=self.mode)
                return res
            except Exception:
                try:
                    return self.bank.take(self.session, difficulty=self.difficulty, mode=self.mode)
                except Exception as e:
                    logging.getLogger('uvicorn.error').warning('Failed to take general question: %s', e)
                    return None

        q = None
        if self.round_question == self.cu_slot:
            q = get_cu_q() or get_gen_q()
        else:
            q = get_gen_q()

        if not q:
            await self.send('loading',message='Creating new questions. Previously played questions will not repeat.')
            try:
                await self.bank.replenish(self.harvester.items)
            except Exception:
                pass
            if self.round_question == self.cu_slot:
                q = get_cu_q() or get_gen_q()
            else:
                q = get_gen_q()

        if not q and allow_recycle:
            try:
                self.bank.reset_seen(self.session,difficulty=self.difficulty if self.difficulty!='all' else None, mode=self.mode if self.mode!='everything' else None)
            except Exception:
                pass
            if self.round_question == self.cu_slot:
                q = get_cu_q() or get_gen_q()
            else:
                q = get_gen_q()

        if not q and self.difficulty == 'all':
            try:
                q = self.bank.take(self.session,difficulty='all',mode=self.mode)
            except Exception:
                q = None

        if not q:
            self.phase='empty'
            await self.send('empty',message='You’ve explored all available questions in this mode & level. Try fresh questions again, change mode or difficulty, or visit Interactive AI.')
            return

        if not self.read_questions:
            self.question=q; self.phase='answering'; self.audio_sent=False
            self.deadline=time.monotonic()+self.seconds
        else:
            self.question=q; self.phase='reading'; self.audio_sent=False
        public={k:v for k,v in q.items() if k not in ('correct_index','explanation','evidence','source_index')}
        if not (public.get('visual') and public['visual'].get('image_url')):
            try:
                visual = await asyncio.wait_for(
                    asyncio.to_thread(resolve_space_visual, q['question'], q.get('concept') or q.get('id'), True, fast_only=True),
                    timeout=0.5
                )
            except Exception as exc:
                logging.getLogger('uvicorn.error').debug('Visual lookup failed for trivia question: %s', exc)
                visual = None
            if visual:
                public['visual'] = visual
                q['visual'] = visual

        await self.send('question',question=public,difficulty=self.difficulty,mode=self.mode,
                        read_questions=bool(self.read_questions),seconds=self.seconds,
                        round=self.round_number,round_question=self.round_question,
                        round_total=self.round_size,round_correct=self.round_correct,
                        round_points=self.round_points,**self.bank.stats(self.session))
        if self.read_questions:
            self.task=asyncio.create_task(self.narrate(self.question_text(),'question'))
        else:
            await self.send('answer_window',question_id=self.question['id'],seconds=self.seconds)
            self.timer=asyncio.create_task(self.expire())
        if len(self.bank.available(self.session,difficulty=self.difficulty,mode=self.mode))<12: self.bank.replenish(self.harvester.items)

    def question_text(self):
        return self.question['question']

    async def open_answers(self,silent=False):
        if self.phase=='answering': return
        if self.phase!='reading' or (not silent and not self.audio_sent): return
        if silent:
            await self.cancel_tasks()
        self.phase='answering'; self.deadline=time.monotonic()+self.seconds
        await self.send('answer_window',question_id=self.question['id'],seconds=self.seconds)
        self.timer=asyncio.create_task(self.expire())

    async def expire(self):
        await asyncio.sleep(max(0,self.deadline-time.monotonic()))
        if self.phase=='answering': await self.finish(None)

    async def finish(self,index):
        if self.phase not in ('answering','recognizing'): return
        self.phase='result'
        if self.timer and self.timer is not asyncio.current_task(): self.timer.cancel()
        q=self.question; correct=index==q['correct_index']
        time_left=max(0.0,self.deadline-time.monotonic()) if index is not None else 0.0
        stats=self.bank.record(self.session,q,correct,time_left=time_left)
        if correct:
            self.round_correct+=1
        question_pts=stats.get('question_points',stats.get('round_points',0))
        self.round_points+=question_pts
        is_round_complete=(self.round_question>=self.round_size)
        cleaned_stats={k:v for k,v in stats.items() if k not in ('round_points','question_points')}
        await self.send('result',question_id=q['id'],selected=index,correct=correct,
                        correct_index=q['correct_index'],explanation=q['explanation'],
                        difficulty=self.difficulty,mode=self.mode,round=self.round_number,
                        round_question=self.round_question,round_total=self.round_size,
                        round_correct=self.round_correct,round_points=self.round_points,
                        question_points=question_pts,
                        round_complete=is_round_complete,**cleaned_stats)
        self.audio_sent=False
        self.task=asyncio.create_task(asyncio.sleep(0))

    async def answer(self,text=None,index=None):
        if self.phase!='answering': return
        if time.monotonic()>self.deadline: await self.finish(None); return
        if text is not None: index=parse_answer(text,self.question['options'])
        if type(index) is not int or not 0<=index<4:
            await self.send('answer_retry',message='Say “option one”, “option two”, “option three”, or “option four”.')
            return
        await self.finish(index)

    async def voice(self,audio):
        if self.phase=='setup':
            self.phase='recognizing'
            if self.task and not self.task.done(): self.task.cancel()
            await self.send('recognizing')
            async def run_setup_voice():
                try:
                    result=await asyncio.wait_for(asyncio.get_running_loop().run_in_executor(self.executor,self.recognize,audio,False),10)
                    await self.send('heard',text=result.text)
                    diff=parse_difficulty(result.text) if result.status=='accepted' else None
                    mode=parse_mode(result.text) if result.status=='accepted' else None
                    if mode is not None and diff is not None:
                        self.mode=mode
                        self.difficulty=diff
                        self.reset_round()
                        await self.send('mode_selected',mode=self.mode,heard=result.text)
                        await self.send('difficulty_selected',difficulty=self.difficulty,heard=result.text)
                        self.phase='idle'
                        await self.next()
                        return
                    elif diff is not None:
                        self.difficulty=diff
                        self.reset_round()
                        await self.send('difficulty_selected',difficulty=self.difficulty,heard=result.text)
                        self.phase='idle'
                        await self.next()
                        return
                    elif mode is not None:
                        self.mode=mode
                        self.reset_round()
                        await self.send('mode_selected',mode=self.mode,heard=result.text)
                        await self.send('setup',session=self.session,difficulty=self.difficulty,mode=self.mode,round=self.round_number,round_question=self.round_question,round_total=self.round_size,**self.bank.stats(self.session))
                        self.phase='setup'
                        return
                except asyncio.CancelledError: raise
                except Exception: pass
                self.phase='setup'
                await self.send('setup_retry',message='Say a mode (“Solar system”, “Galaxy”, “Universe”, “Everything”) or difficulty level, or tap a choice.')
            self.task=asyncio.create_task(run_setup_voice())
            return

        if self.phase!='answering' or time.monotonic()>self.deadline: return
        # Receipt before the deadline counts. Give STT bounded time to finish.
        self.phase='recognizing'
        if self.timer: self.timer.cancel()
        await self.send('recognizing')
        async def run():
            try:
                result=await asyncio.wait_for(asyncio.get_running_loop().run_in_executor(self.executor,self.recognize,audio,False),10)
                index=parse_answer(result.text,self.question['options']) if result.status=='accepted' else None
                await self.send('heard',text=result.text)
                if index is not None: await self.finish(index); return
            except asyncio.CancelledError: raise
            except Exception: pass
            self.phase='answering'
            remaining=self.deadline-time.monotonic()
            if remaining<=0: await self.finish(None)
            else:
                await self.send('answer_retry',message='That wasn’t a clear option. Try again or tap an answer.')
                await self.send('answer_window',question_id=self.question['id'],seconds=remaining)
                self.timer=asyncio.create_task(self.expire())
        self.task=asyncio.create_task(run())

    async def run(self):
        await self.ws.accept()
        await self.send('setup',session=self.session,difficulty=self.difficulty,mode=self.mode,round=self.round_number,round_question=self.round_question,round_total=self.round_size,**self.bank.stats(self.session))
        self.task=asyncio.create_task(asyncio.sleep(0))
        try:
            while True:
                message=await self.ws.receive()
                if message['type']=='websocket.disconnect': break
                if message.get('bytes') is not None:
                    data=message['bytes']
                    if 4<=len(data)<=16000*8*4 and len(data)%4==0:
                        await self.voice(np.frombuffer(data,dtype='<f4'))
                    continue
                try: data=json.loads(message.get('text',''))
                except (ValueError,TypeError): continue
                if not isinstance(data,dict): continue
                kind=data.get('type')
                if kind in ('start','choose_difficulty','select_difficulty'):
                    new_mode=data.get('mode')
                    if not new_mode and data.get('text'):
                        new_mode=parse_mode(data['text'])
                    if new_mode in ('everything','solar-system','galaxy','universe'):
                        self.mode=new_mode
                        await self.send('mode_selected',mode=self.mode)
                    new_diff=data.get('difficulty')
                    if not new_diff and data.get('text'):
                        new_diff=parse_difficulty(data['text'])
                    if new_diff in ('all','easy','medium','hard','expert'):
                        self.difficulty=new_diff
                        await self.send('difficulty_selected',difficulty=self.difficulty,mode=self.mode)
                    self.reset_round()
                    self.phase='idle'
                    await self.next()
                elif kind in ('choose_mode','select_mode','set_mode'):
                    new_mode=data.get('mode')
                    if not new_mode and data.get('text'):
                        new_mode=parse_mode(data['text'])
                    if new_mode in ('everything','solar-system','galaxy','universe'):
                        self.mode=new_mode
                        await self.send('mode_selected',mode=self.mode)
                        if data.get('fetch_next') or data.get('start'):
                            self.reset_round()
                            self.phase='idle'
                            await self.next()
                elif kind in ('change_difficulty','change_mode'):
                    await self.cancel_tasks()
                    self.phase='setup'
                    self.question=None
                    self.reset_round()
                    await self.send('setup',session=self.session,difficulty=self.difficulty,mode=self.mode,round=self.round_number,round_question=self.round_question,round_total=self.round_size,**self.bank.stats(self.session))
                    self.task=asyncio.create_task(asyncio.sleep(0))
                elif kind=='next': await self.next()
                elif kind=='resume': await self.next(allow_recycle=True)
                elif kind=='set_difficulty':
                    new_diff=data.get('difficulty','all')
                    if new_diff in ('all','easy','medium','hard','expert'):
                        self.difficulty=new_diff
                        await self.send('difficulty_changed',difficulty=self.difficulty)
                        if data.get('fetch_next') or self.phase in ('idle','empty'):
                            self.reset_round()
                            self.phase='idle'
                            await self.next()
                elif kind=='reset_score':
                    stats=self.bank.reset_score(self.session)
                    self.reset_round()
                    await self.send('score_reset',difficulty=self.difficulty,mode=self.mode,round=self.round_number,round_question=self.round_question,round_total=self.round_size,**stats)
                    if self.phase in ('empty','paused'):
                        await self.next()
                elif kind=='pause':
                    self.phase='paused'; await self.cancel_tasks(); await self.send('paused')
                elif self.phase=='setup':
                    if kind=='read_silently':
                        await self.cancel_tasks()
                        self.audio_sent=False
                        await self.send('narration_done',kind='setup',question_id='setup')
                elif self.question and data.get('question_id')==self.question['id']:
                    if kind=='playback_finished': await self.open_answers()
                    elif kind=='read_silently': await self.open_answers(silent=True)
                    elif kind=='answer': await self.answer(text=data.get('text'),index=data.get('index'))
                    elif kind=='retry_narration' and self.phase=='reading':
                        await self.cancel_tasks(); self.task=asyncio.create_task(self.narrate(self.question_text(),'question'))
        finally:
            await self.cancel_tasks()
