import{createContext,useContext,useEffect,useState,type ReactNode,type Dispatch,type SetStateAction}from'react';
import{initial}from'../services/adaptive';
import type{State}from'../types';
const Ctx=createContext<[State,Dispatch<SetStateAction<State>>]>([initial,()=>{}]);
export function StoreProvider({children}:{children:ReactNode}){
  const[s,set]=useState<State>(()=>{try{return JSON.parse(localStorage.getItem('qf-api')!)??initial}catch{return initial}});
  useEffect(()=>localStorage.setItem('qf-api',JSON.stringify(s)),[s]);
  return<Ctx.Provider value={[s,set]}>{children}</Ctx.Provider>;
}
export const useStore=()=>useContext(Ctx);
