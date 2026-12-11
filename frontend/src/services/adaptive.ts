import type { Result, State } from '../types';

export const initial: State = { name: 'Гость', results: [] };

export const score = (result: Result) =>
  result.correctAnswers || result.log.filter((entry) => entry.feedback.ok).length;

export const accuracy = (results: Result[]) => {
  const answered = results.reduce(
    (total, result) => total + (result.totalAnswered || result.log.length),
    0
  );
  if (!answered) return 0;
  const correct = results.reduce((total, result) => total + score(result), 0);
  return Math.round((100 * correct) / answered);
};
