import{useState}from'react';
import{getCatalog}from'../services/quizService';
import{Remote}from'../components/Remote';
import{QuizCard}from'../components/ui';
function List({categories,quizzes}:Awaited<ReturnType<typeof getCatalog>>){
  const[text,setText]=useState(''),[cat,setCat]=useState(''),[lvl,setLvl]=useState('');
  const list=quizzes.filter(q=>q.title.toLowerCase().includes(text.toLowerCase())&&(!cat||q.category===cat)&&(!lvl||String(q.level)===lvl));
  return<><h1 className="text-3xl font-bold">Каталог</h1>
  <div className="grid gap-3 sm:grid-cols-3"><input className="field" placeholder="Поиск по названию" value={text} onChange={e=>setText(e.target.value)}/>
  <select className="field" value={cat} onChange={e=>setCat(e.target.value)}><option value="">Все категории</option>{categories.map(c=><option key={c.id}>{c.name}</option>)}</select>
  <select className="field" value={lvl} onChange={e=>setLvl(e.target.value)}><option value="">Любая сложность</option>{[...new Set(quizzes.flatMap(q=>q.level===undefined?[]:[String(q.level)]))].map(n=><option key={n}>{n}</option>)}</select></div>
  <div className="grid gap-4 md:grid-cols-3">{list.map(q=><QuizCard key={q.id} quiz={q}/>)}</div>{!list.length&&<p>Ничего не найдено. Измените фильтры.</p>}</>;
}
export default function Explore(){return<Remote load={getCatalog}>{c=><List {...c}/>}</Remote>}
