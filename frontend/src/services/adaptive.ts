import type{Result,State}from'../types';
export const initial:State={name:'Гость',results:[]};
export const score=(r:Result)=>r.log.filter(e=>e.feedback.ok).length;
export const accuracy=(r:Result[])=>{const l=r.flatMap(x=>x.log).filter(e=>e.feedback.ok!==undefined);return l.length?Math.round(100*l.filter(e=>e.feedback.ok).length/l.length):0};
