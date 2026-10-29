import test from 'node:test';
import assert from 'node:assert/strict';
import { ForegroundGate } from '../src/audio/foreground.js';
test('silence and a brief click do not begin recording',()=>{
 const gate=new ForegroundGate();
 for(let i=0;i<100;i++) assert.equal(gate.update(new Float32Array(1024)).onset,false);
 assert.equal(gate.update(new Float32Array(1024).fill(.1)).onset,false);
 assert.equal(gate.update(new Float32Array(1024)).onset,false);
});
test('quiet sustained onset is retained below the previous fixed threshold',()=>{
 const gate=new ForegroundGate(); let result;
 for(let i=0;i<4;i++) result=gate.update(new Float32Array(1024).fill(.003));
 assert.equal(result.onset,true);
});

test('steady background energy does not hold the gate open',()=>{
 const gate=new ForegroundGate();let result;
 for(let i=0;i<80;i++) result=gate.update(new Float32Array(1024).fill(.01),true);
 assert.equal(result.voiced,false);
});
