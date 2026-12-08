import{useState}from'react';
import{useStore}from'../hooks/useStore';
import{ServerCard}from'../components/Remote';
import{getHistory,getProgress,resetAdaptation}from'../services/quizService';
import{History}from'../components/ui';
export default function Settings(){
  const[s,set]=useStore(),[name,setName]=useState(s.name),[msg,setMsg]=useState(''),[ask,setAsk]=useState(false),[ver,setVer]=useState(0),[busy,setBusy]=useState(false),[err,setErr]=useState('');
  const reset=async()=>{if(!ask)return setAsk(true);setBusy(true);setErr('');try{await resetAdaptation();setVer(ver+1);setErr('Адаптация сброшена')}catch(e){setErr((e as Error).message)}setBusy(false);setAsk(false)};
  return<><h1 className="text-3xl font-bold">Настройки</h1>
  <div className="card space-y-3"><label className="block">Имя<input className="field" value={name} onChange={e=>setName(e.target.value)}/></label><button className="btn" disabled={!name.trim()} onClick={()=>{set({...s,name:name.trim()});setMsg('Сохранено')}}>Сохранить</button> <span role="status">{msg}</span></div>
  <div key={ver} className="space-y-5"><ServerCard title="Параметры адаптации" load={getProgress}/><ServerCard title="История изменений" load={getHistory}/></div>
  <div><button className="btn" disabled={busy} onClick={reset}>{busy?'Сбрасываем…':ask?'Подтвердить сброс':'Сбросить адаптацию'}</button>{ask&&!busy&&<button className="ml-3" onClick={()=>setAsk(false)}>Отмена</button>}<p role="status">{err}</p></div>
  <History items={s.results}/></>;
}
