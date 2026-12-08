
import{useEffect,useState}from'react';
import{useNavigate}from'react-router-dom';
import*as api from'../services/quizService';
import{useStore}from'./useStore';
import type{Entry,Feedback,Question,Quiz}from'../types';

interface Run{
  attempt:string;
  q:Question|null;
  fb:Feedback|null;
  log:Entry[];
}

export function useQuiz(quiz:Quiz){
  const key='qf-attempt-'+quiz.id;
  const[,set]=useStore();
  const nav=useNavigate();

  const[run,setRun]=useState<Run|null>(()=>{
    try{
      return JSON.parse(localStorage.getItem(key)!);
    }catch{
      return null;
    }
  });

  const[busy,setBusy]=useState(false);
  const[error,setError]=useState('');
  const[left,setLeft]=useState(30);

  const save=(r:Run)=>{
    localStorage.setItem(key,JSON.stringify(r));
    setRun(r);
  };

  const act=async(fn:()=>Promise<void>)=>{
    setBusy(true);
    setError('');
    try{
      await fn();
    }catch(e){
      setError((e as Error).message);
    }
    setBusy(false);
  };

  const start=()=>act(async()=>{
    const attempt=await api.startAttempt(quiz.id);
    save({
      attempt,
      q:await api.nextQuestion(attempt),
      fb:null,
      log:[]
    });
  });

  useEffect(()=>{
    if(!run)start();
  },[]);

  useEffect(()=>{
    setLeft(30);
    const t=setInterval(()=>{
      setLeft(n=>Math.max(0,n-1));
    },1000);
    return()=>clearInterval(t);
  },[run?.q?.id]);

  const answer=(option:string|number)=>act(async()=>{
    if(!run?.q||run.fb)return;
    const fb=await api.sendAnswer(
      run.attempt,
      run.q.id,
      option
    );
    save({
      ...run,
      fb,
      log:[
        ...run.log,
        {question:run.q,feedback:fb}
      ]
    });
  });

  const finish=async(r:Run)=>{
    const server=await api.completeAttempt(r.attempt);
    const id=r.attempt;

    set(s=>({
      ...s,
      results:[{
        id,
        quizId:quiz.id,
        title:quiz.title,
        category:quiz.category,
        date:new Date().toISOString(),
        log:r.log,
        server
      },...s.results]
    }));

    localStorage.removeItem(key);
    nav('/results/'+id);
  };

  const next=()=>act(async()=>{
    if(!run)return;
    const q=run.fb
      ?await api.nextQuestion(run.attempt)
      :null;

    if(q){
      save({...run,q,fb:null});
    }else{
      await finish(run);
    }
  });

  const restart=()=>{
    localStorage.removeItem(key);
    setRun(null);
    start();
  };

  return{run,busy,error,left,answer,next,restart};
}
