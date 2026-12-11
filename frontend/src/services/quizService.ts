import { request } from './apiClient';
import * as contract from './contract';
import type {
  AdaptationEventRow,
  AttemptResult,
  ProgressRow,
} from '../types';

const post = (body?: object): RequestInit => ({
  method: 'POST',
  body: body ? JSON.stringify(body) : undefined,
});

let demoUserId: number | undefined;

const getDemoUserId = async (force = false) => {
  if (!force && demoUserId !== undefined) return demoUserId;
  const user = await request<{ id: number }>('/demo/user');
  demoUserId = user.id;
  return demoUserId;
};

export const getCatalog = async () => {
  const [rawCategories, rawQuizzes] = await Promise.all([
    request('/categories'),
    request('/quizzes'),
  ]);
  const categories = contract.toCategories(rawCategories);
  return {
    categories,
    quizzes: contract.toQuizzes(rawQuizzes),
  };
};

export const getQuiz = async (id: string, preview = false) => {
  const suffix = preview ? '?preview=true' : '';
  return contract.toQuiz(
    await request(`/quizzes/${encodeURIComponent(id)}${suffix}`)
  );
};

export const startAttempt = async (quizId: string, preview = false) =>
  contract.toAttemptId(
    await request(
      `/attempts?user_id=${await getDemoUserId()}&quiz_id=${encodeURIComponent(
        quizId
      )}${preview ? '&preview=true' : ''}`,
      post()
    )
  );

export const nextQuestion = async (attemptId: string) =>
  contract.toQuestion(await request(`/attempts/${attemptId}/next`));

export const sendAnswer = async (
  attemptId: string,
  questionId: string | number,
  optionId: string | number | null,
  timedOut = false
) =>
  contract.toFeedback(
    await request(
      `/attempts/${attemptId}/answer`,
      post({
        question_id: Number(questionId),
        option_id: optionId === null ? null : Number(optionId),
        timed_out: timedOut,
      })
    ),
    optionId
  );

export const completeAttempt = (attemptId: string) =>
  request<{
    attempt_id: number;
    total_answered: number;
    correct_answers: number;
    score_percent: number;
  }>(`/attempts/${attemptId}/complete`, post());

export const getAttemptResult = async (attemptId: string): Promise<AttemptResult> =>
  contract.toAttemptResult(await request(`/attempts/${attemptId}/result`));

export const getProgress = async (): Promise<ProgressRow[]> => {
  try {
    return contract.toProgressRows(
      await request(`/users/${await getDemoUserId()}/progress`)
    );
  } catch (error) {
    // A local database can be recreated while the tab is open. Refresh the
    // demo identity once instead of showing a misleading 404.
    if ((error as { status?: number }).status !== 404) throw error;
    demoUserId = undefined;
    return contract.toProgressRows(
      await request(`/users/${await getDemoUserId()}/progress`)
    );
  }
};

export const getHistory = async (): Promise<AdaptationEventRow[]> => {
  try {
    return contract.toAdaptationEvents(
      await request(`/users/${await getDemoUserId()}/adaptation-history`)
    );
  } catch (error) {
    if ((error as { status?: number }).status !== 404) throw error;
    demoUserId = undefined;
    return contract.toAdaptationEvents(
      await request(`/users/${await getDemoUserId()}/adaptation-history`)
    );
  }
};

export const resetAdaptation = async () => {
  try {
    return await request(
      `/users/${await getDemoUserId()}/adaptation/reset`,
      post()
    );
  } catch (error) {
    if ((error as { status?: number }).status !== 404) throw error;
    demoUserId = undefined;
    return request(`/users/${await getDemoUserId()}/adaptation/reset`, post());
  }
};

export type { AttemptResult };
