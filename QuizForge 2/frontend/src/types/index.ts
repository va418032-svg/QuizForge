type Id=string|number;
export interface Category{id:Id;name:string}
export interface Quiz{id:string;title:string;category:string;level?:Id;total?:number}
export interface Question{id:Id;text:string;mechanic?:string;image_url?:string|null;options:{id:Id;text:string}[]}
export interface Feedback{chosen:Id;ok?:boolean;correctId?:Id;explanation?:string}
export interface Entry{question:Question;feedback:Feedback}
export interface Result{id:string;quizId:string;title:string;category:string;date:string;log:Entry[];server:unknown}
export interface State{name:string;results:Result[]}
