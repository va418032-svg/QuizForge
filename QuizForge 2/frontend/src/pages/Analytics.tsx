import{useStore}from'../hooks/useStore';
import{accuracy}from'../services/adaptive';
import{ServerCard}from'../components/Remote';
import{getHistory,getProgress}from'../services/quizService';
import{Chart,History}from'../components/ui';
export default function Analytics(){
  const[{results}]=useStore(),old=[...results].reverse();
  return<><h1 className="text-3xl font-bold">Аналитика</h1>
  <div className="grid gap-4 lg:grid-cols-2"><Chart title="Точность по попыткам, %" data={old.map((r,i)=>({x:String(i+1),y:accuracy([r])}))}/><ServerCard title="Изменение сложности и история адаптации" load={getHistory}/></div>
  <div className="card"><h2 className="font-semibold">Знания по категориям</h2>{[...new Set(results.map(r=>r.category))].map(c=>{const p=accuracy(results.filter(r=>r.category===c));return<div key={c} className="mt-3 text-sm">{c}: точность {p}%<div className="h-2 rounded bg-slate-100"><div className="h-2 rounded bg-indigo-500" style={{width:p+'%'}}/></div></div>})}</div>
  <ServerCard title="Прогресс" load={getProgress}/>
  <History items={results}/></>;
}
