const BASE=import.meta.env.VITE_API_URL??'/api';
export async function request<T=unknown>(path:string,init?:RequestInit):Promise<T>{
  let r:Response;
  try{r=await fetch(BASE+path,{headers:{'Content-Type':'application/json'},...init})}
  catch{throw new Error('Нет связи с сервером. Проверьте, что frontend и backend запущены.')}
  const text=await r.text();let body:any=null;
  try{body=text?JSON.parse(text):null}catch{if(r.ok)throw new Error(`${path}: сервер вернул не JSON`)}
  if(!r.ok){const d=body?.detail;throw new Error(`Ошибка ${r.status} (${path}): ${d?typeof d==='string'?d:JSON.stringify(d):'проверьте, что backend запущен на порту 8001'}`)}
  return body as T;
}
