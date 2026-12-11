export type Id = string | number;
export type Mechanic = 'choice' | 'image_guess' | 'true_false' | 'blitz';

export interface Category {
  id: Id;
  name: string;
  description?: string | null;
}

export interface Quiz {
  id: string;
  title: string;
  category: string;
  level?: number;
  total?: number;
  mechanic: Mechanic;
  time_limit_seconds: number;
  preview: boolean;
}

export interface Question {
  id: Id;
  text: string;
  mechanic: Mechanic;
  image_url?: string | null;
  image_attribution?: string | null;
  selection_reason?: string | null;
  difficulty?: number;
  options: { id: Id; text: string }[];
}

export interface Feedback {
  chosen: Id | null;
  ok?: boolean;
  correctId?: Id;
  explanation?: string;
  timedOut?: boolean;
  knowledgeScore?: number;
  difficulty?: number;
}

export interface Entry {
  question: Question;
  feedback: Feedback;
}

export interface ResultAnswer {
  question_id: number;
  prompt: string;
  explanation?: string | null;
  difficulty: number;
  mechanic: Mechanic;
  image_url?: string | null;
  chosen_option_id?: number | null;
  chosen_text?: string | null;
  correct_option_id?: number | null;
  correct_text?: string | null;
  is_correct: boolean;
  timed_out: boolean;
}

export interface AdaptationSummary {
  old_score: number;
  new_score: number;
  old_difficulty: number;
  new_difficulty: number;
  current_score: number;
  current_difficulty: number;
  next_difficulty: number;
}

export interface AttemptResult {
  attempt_id: number;
  quiz_id: number;
  title: string;
  category_name?: string | null;
  completed: boolean;
  total_answered: number;
  correct_answers: number;
  score_percent: number;
  answers: ResultAnswer[];
  adaptation: AdaptationSummary;
}

export interface ProgressRow {
  category_id: number;
  category_name: string;
  knowledge_score: number;
  current_difficulty: number;
  total_answered: number;
  total_correct: number;
  accuracy_percent: number;
  updated_at: string;
}

export interface AdaptationEventRow {
  id: number;
  category_id: number;
  category_name: string;
  old_score: number;
  new_score: number;
  old_difficulty: number;
  new_difficulty: number;
  reason: string;
  created_at: string;
}

export interface Result {
  id: string;
  attemptId: number;
  quizId: string;
  title: string;
  category: string;
  date: string;
  log: Entry[];
  totalAnswered: number;
  correctAnswers: number;
  scorePercent: number;
}

export interface State {
  name: string;
  results: Result[];
}
