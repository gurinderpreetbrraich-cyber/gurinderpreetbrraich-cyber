const Run=require('../docs/engine.js'),assert=require('node:assert/strict');
const values=Array.from({length:365},(_,i)=>i%25+1);
const first=new Run(values,20261231,185),second=new Run(values,20261231,185);
assert.deepEqual(first.food,second.food);
assert.notDeepEqual(first.food,new Run(values,20270101,185).food);
const single=new Run([12],1,185);
single.state='playing';
while(single.state==='playing')single.tick();
assert.equal(single.state,'won');assert.equal(single.score,12);
const crash=new Run(values,2,185);
crash.state='playing';crash.turn(-1,0);crash.tick();assert.equal(crash.body[0][0],7);
crash.turn(0,-1);crash.turn(-1,0);crash.tick();crash.tick();crash.turn(0,1);crash.tick();
assert.equal(crash.state,'over');
const wall=new Run(values,3,185);
wall.state='playing';wall.turn(0,-1);for(let i=0;i<8;i++)wall.tick();
assert.equal(wall.state,'over');
first.state='playing';
for(let i=0;i<365;i++){
  assert.equal(first.food.length,Math.min(5,365-i));
  const f=first.food[0];
  assert.ok(!first.body.some(([x,y])=>f.x===x&&f.y===y));
  // Place the head beside the next target to exercise every spawn and score.
  first.body=[[f.x===0?1:f.x-1,f.y]];
  first.dir=f.x===0?[-1,0]:[1,0];
  first.tick();
}
assert.equal(first.state,'won');assert.equal(first.score,first.total);assert.ok(first.delay<185);
console.log('Game tests passed');
