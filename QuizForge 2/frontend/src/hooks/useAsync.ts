import{useCallback,useEffect,useState}from'react';
export function useAsync<T>(fn:()=>Promise<T>){
  const[s,set]=useState<{data?:T;error?:string;loading:boolean}>({loading:true});
  const reload=useCallback(()=>{set({loading:true});fn().then(data=>set({data,loading:false}),e=>set({error:e.message,loading:false}))},[fn]);
  useEffect(reload,[reload]);
  return{...s,reload};
}
