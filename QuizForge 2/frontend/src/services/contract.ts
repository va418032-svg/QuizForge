
import type { Category, Feedback, Question, Quiz } from '../types';

// Перемешивание вариантов ответов
function shuffle<T>(items: T[]): T[] {
  const result = [...items];

  for (let i = result.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [result[i], result[j]] = [result[j], result[i]];
  }

  return result;
}

function need(o: any, where: string, ...keys: string[]): any {
  for (const k of keys) {
    if (o?.[k] !== undefined && o[k] !== null) {
      return o[k];
    }
  }

  throw new Error(
    `Формат ${where}: нет поля ${keys.join(' / ')}. Получено: ${
      Object.keys(o ?? {}).join(', ') || String(o)
    }`
  );
}

const list = (x: any, where: string): any[] =>
  Array.isArray(x) ? x : need(x, where, 'items');

export const toCategories = (x: any): Category[] =>
  list(x, 'categories').map((c) => ({
    id: need(c, 'category', 'id'),
    name: need(c, 'category', 'name', 'title'),
  }));

export const toQuiz = (q: any, cats: Category[] = []): Quiz => ({
  id: String(need(q, 'quiz', 'id')),
  title: need(q, 'quiz', 'title', 'name'),
  category:
    q.category?.name ??
    q.category_name ??
    (typeof q.category === 'string' ? q.category : undefined) ??
    cats.find((c) => c.id === q.category_id)?.name ??
    'Без категории',
  level: q.difficulty ?? q.difficulty_level ?? q.level,
  total: q.questions?.length ?? q.question_count,
});

export const toQuizzes = (x: any, cats: Category[]) =>
  list(x, 'quizzes').map((q) => toQuiz(q, cats));

export const toAttemptId = (x: any): string =>
  String(need(x, 'attempt', 'attempt_id', 'id'));

export function toQuestion(x: any): Question | null {
  if (
    x === null ||
    x.question === null ||
    x.completed === true ||
    x.finished === true
  ) {
    return null;
  }

  const q = x.question ?? x;

  const options = need(q, 'question', 'options').map((o: any) => ({
    id: need(o, 'option', 'id', 'option_id'),
    text: need(o, 'option', 'text', 'option_text'),
  }));

  return {
    id: need(q, 'question', 'id', 'question_id'),
    text: need(q, 'question', 'text', 'question_text', 'prompt'),
    mechanic: q.mechanic ?? 'choice',
    image_url: q.image_url ?? null,
    options: shuffle(options),
  };
}

export const toFeedback = (
  x: any,
  chosen: Feedback['chosen']
): Feedback => ({
  chosen,
  ok: x?.is_correct ?? x?.correct,
  correctId: x?.correct_option_id,
  explanation: x?.explanation,
});
