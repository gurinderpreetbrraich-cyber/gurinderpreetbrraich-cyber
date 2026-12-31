"use strict";
class Run {
  constructor(values, seed, speed) {
    this.width=24; this.height=12;
    this.random=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296);
    this.moves=[]; this.dir=[1,0]; this.speed=speed;
    this.body=[[6,6],[5,6],[4,6],[3,6],[2,6]];
    this.score=0; this.done=new Set(); this.food=[];
    this.total=values.reduce((a,b)=>a+b,0);
    this.pending=values.flatMap((n,i)=>n?[{n,i}]:[]);
    this.days=this.pending.length;
    this.state='ready';
    for(let i=this.days-1;i>0;i--){
      const j=Math.floor(this.random()*(i+1));
      [this.pending[i],this.pending[j]]=[this.pending[j],this.pending[i]];
    }
    this.spawn(true);
  }
  get delay(){return Math.max(85,this.speed-6*Math.floor(this.done.size/3))}
  spawn(first=false){
    while(this.food.length<5&&this.pending.length){
      const candidates=[];
      for(let y=0;y<this.height;y++)for(let x=0;x<this.width;x++){
        const [hx,hy]=this.body[0];
        if(first&&!this.food.length&&(y!==hy||x<hx+4||x>hx+9))continue;
        if(Math.abs(x-hx)+Math.abs(y-hy)<3)continue;
        if(this.body.some(([a,b])=>a===x&&b===y))continue;
        if(this.food.some(f=>Math.abs(x-f.x)+Math.abs(y-f.y)<4))continue;
        candidates.push({x,y});
      }
      const spot=candidates[Math.floor(this.random()*candidates.length)];
      this.food.push({...this.pending.pop(),...spot});
    }
  }
  turn(dx,dy){
    if(this.state!=='playing'||this.moves.length>=2)return;
    const [x,y]=this.moves.at(-1)||this.dir;
    if(dx*x+dy*y===0)this.moves.push([dx,dy]);
  }
  tick(){
    if(this.state!=='playing')return;
    this.dir=this.moves.shift()||this.dir;
    const x=this.body[0][0]+this.dir[0],y=this.body[0][1]+this.dir[1];
    const fruit=this.food.find(f=>f.x===x&&f.y===y);
    const grow=fruit&&this.body.length<32;
    if(x<0||x>=this.width||y<0||y>=this.height||
      this.body.slice(0,grow?this.body.length:-1).some(([a,b])=>a===x&&b===y)){
      this.state='over';return;
    }
    this.body.unshift([x,y]);
    if(!grow)this.body.pop();
    if(fruit){
      this.score+=fruit.n;this.done.add(fruit.i);
      this.food=this.food.filter(f=>f!==fruit);
      if(this.done.size===this.days)this.state='won';
      else this.spawn();
      return fruit;
    }
  }
}
if(typeof module!=='undefined')module.exports=Run;
