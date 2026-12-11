import { request } from './apiClient';

export interface Topic {
  id: number;
  slug: string;
  title: string;
  popularity: number;
  popularity_reason: string;
  source_mode: 'live' | 'demo';
  metric_label: string;
  updated_at: string;
}

export interface Source {
  id: number;
  title: string;
  url: string;
  publisher: string;
  excerpt: string;
  type: string;
  quote?: string;
}

export interface FactoryQuiz {
  id: number;
  title: string;
  status: string;
  mechanic: string;
  time_limit_seconds: number;
  question_count: number;
}

export interface EditorQuestion {
  id: number;
  prompt: string;
  explanation: string;
  difficulty: number;
  mechanic: string;
  image_url: string | null;
  image_attribution: string | null;
  verified: boolean;
  edited: boolean;
  options: { id: number; text: string; is_correct: boolean }[];
  sources: Source[];
}

export interface EditorQuiz {
  id: number;
  title: string;
  description: string;
  status: string;
  mechanic: string;
  time_limit_seconds: number;
  generation_note: string;
  questions: EditorQuestion[];
}

export interface SaveQuestionPayload {
  prompt: string;
  explanation: string;
  options: string[];
  correct_index: number;
  verified: boolean;
}

export const getTopics = () => request<Topic[]>('/factory/topics');

export const refreshTopics = () =>
  request<{ updated: number; topics: Topic[] }>('/factory/refresh', {
    method: 'POST',
    body: JSON.stringify({}),
  });

export const getSources = (id: number) =>
  request<Source[]>(`/factory/topics/${id}/sources`);

export const getFactoryQuizzes = (id: number) =>
  request<FactoryQuiz[]>(`/factory/topics/${id}/quizzes`);

export const generateQuizzes = (topic_id: number) =>
  request<{ created: FactoryQuiz[]; count: number; message: string }>(
    '/factory/generate',
    { method: 'POST', body: JSON.stringify({ topic_id }) }
  );

export const getEditorQuiz = (id: number) =>
  request<EditorQuiz>(`/factory/quizzes/${id}`);

export const saveQuestion = (id: number, payload: SaveQuestionPayload) =>
  request(`/factory/questions/${id}`, {
    method: 'PUT',
    body: JSON.stringify(payload),
  });

export const markReady = (id: number) =>
  request(`/factory/quizzes/${id}/ready`, {
    method: 'POST',
    body: JSON.stringify({}),
  });
