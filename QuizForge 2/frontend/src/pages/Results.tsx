import{Link,Navigate,useParams}from'react-router-dom';
import{useStore}from'../hooks/useStore';
import{accuracy,score}from'../services/adaptive';
import{Data}from'../components/Remote';
import{Stat}from'../components/ui';
export default function Results(){
  const[{results}]=useStore(),{id}=useParams(),r=results.find(x=>x.id===id);
  if(!r)return<Navigate to="/"/>;
  const known=r.log.every(e=>e.feedback.ok!==undefined);
  return<><h1 className="text-3xl font-bold">{r.title}: результат</h1>
  <div className="grid gap-4 sm:grid-cols-2"><Stat label="Балл" value={known?`${score(r)} из ${r.log.length}`:'—'}/><Stat label="Правильных ответов" value={known?accuracy([r])+'%':'—'}/></div>
  <div className="card"><h2 className="mb-2 font-semibold">Итог сервера и изменение сложности</h2><Data value={r.server}/></div>
  <h2 className="font-semibold">Разбор ошибок</h2>
  {r.log.filter(e=>e.feedback.ok===false).map(({question:q,feedback:f})=><div key={q.id} className="card"><b>{q.text}</b><p className="text-rose-600">Ваш ответ: {q.options.find(o=>o.id===f.chosen)?.text}</p><p className="text-emerald-700">{q.options.find(o=>o.id===f.correctId)?.text}</p><p>{f.explanation}</p></div>)}
  <Link className="btn self-start" to={'/quiz/'+r.quizId}>Пройти ещё раз</Link></>;
}
