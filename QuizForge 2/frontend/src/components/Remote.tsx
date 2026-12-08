import type{ReactNode}from'react';
import{useAsync}from'../hooks/useAsync';
export function Remote<T>({load,children}:{load:()=>Promise<T>;children:(d:T)=>ReactNode}){
  const{data,error,loading,reload}=useAsync(load);
  if(loading)return<p className="card animate-pulse" role="status">Загрузка…</p>;
  if(error)return<div className="card" role="alert"><p className="text-rose-600">{error}</p><button className="btn mt-3" onClick={reload}>Повторить</button></div>;
  return<>{children(data as T)}</>;
}
// Показывает ответ сервера как есть, не предполагая названия полей.
export function Data({value}:{value:unknown}):import("react").JSX.Element{
  if(value===null||typeof value!=='object')return<span>{String(value??'—')}</span>;
  const e=Object.entries(value);
  if(!e.length)return<span className="text-slate-500">Нет данных</span>;
  return<div className="space-y-1 text-sm">{e.map(([k,v])=><div key={k} className="border-t border-slate-100 pt-1">{!Array.isArray(value)&&<span className="mr-2 text-slate-500">{k}:</span>}<Data value={v}/></div>)}</div>;
}
export const ServerCard=({title,load}:{title:string;load:()=>Promise<unknown>})=><section><h2 className="mb-2 font-semibold">{title}</h2><Remote load={load}>{d=><div className="card overflow-x-auto"><Data value={d}/></div>}</Remote></section>;
