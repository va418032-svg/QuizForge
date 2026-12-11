import type {
  AdaptationEventRow,
  AttemptResult,
  Category,
  Feedback,
  Mechanic,
  ProgressRow,
  Question,
  Quiz,
  ResultAnswer,
} from '../types';

const MECHANICS: Mechanic[] = ['choice', 'image_guess', 'true_false', 'blitz'];

const asArray = (value: unknown, where: string): unknown[] => {
  if (!Array.isArray(value)) {
    throw new Error(`Формат ${where}: ожидался массив.`);
  }
  return value;
};

const text = (value: unknown, where: string): string => {
  if (typeof value !== 'string' || !value.trim()) {
    throw new Error(`Формат ${where}: ожидалась непустая строка.`);
  }
  return value;
};

const number = (value: unknown, where: string): number => {
  if (typeof value !== 'number' || Number.isNaN(value)) {
    throw new Error(`Формат ${where}: ожидалось число.`);
  }
  return value;
};

const mechanic = (value: unknown, where: string): Mechanic => {
  if (typeof value !== 'string' || !MECHANICS.includes(value as Mechanic)) {
    throw new Error(`Формат ${where}: неизвестная механика «${String(value)}».`);
  }
  return value as Mechanic;
};

export const toCategories = (value: unknown): Category[] =>
  asArray(value, 'categories').map((item) => {
    const category = item as Record<string, unknown>;
    return {
      id: category.id as number,
      name: text(category.name, 'category.name'),
      description:
        typeof category.description === 'string' ? category.description : null,
    };
  });

export const toQuiz = (value: unknown): Quiz => {
  const quiz = value as Record<string, unknown>;
  return {
    id: String(number(quiz.id, 'quiz.id')),
    title: text(quiz.title, 'quiz.title'),
    category:
      typeof quiz.category_name === 'string' && quiz.category_name
        ? quiz.category_name
        : 'Без категории',
    level:
      typeof quiz.difficulty === 'number' ? quiz.difficulty : undefined,
    total: number(quiz.question_count, 'quiz.question_count'),
    mechanic: mechanic(quiz.mechanic, 'quiz.mechanic'),
    time_limit_seconds:
      typeof quiz.time_limit_seconds === 'number'
        ? quiz.time_limit_seconds
        : 0,
    preview: Boolean(quiz.preview),
  };
};

export const toQuizzes = (value: unknown): Quiz[] =>
  asArray(value, 'quizzes').map(toQuiz);

export const toAttemptId = (value: unknown): string => {
  const payload = value as Record<string, unknown>;
  return String(number(payload?.attempt_id, 'attempt.attempt_id'));
};

export function toQuestion(value: unknown): Question | null {
  const payload = value as Record<string, unknown>;
  if (payload?.completed === true || payload?.question == null) {
    return null;
  }
  const question = payload.question as Record<string, unknown>;
  const options = asArray(question.options, 'question.options').map((item) => {
    const option = item as Record<string, unknown>;
    return {
      id: option.id as number,
      text: text(option.text, 'option.text'),
    };
  });
  if (!options.length) {
    throw new Error('Формат question.options: список вариантов пуст.');
  }
  return {
    id: question.id as number,
    text: text(question.prompt, 'question.prompt'),
    mechanic: mechanic(question.mechanic, 'question.mechanic'),
    image_url:
      typeof question.image_url === 'string' ? question.image_url : null,
    image_attribution:
      typeof question.image_attribution === 'string'
        ? question.image_attribution
        : null,
    selection_reason:
      typeof question.selection_reason === 'string'
        ? question.selection_reason
        : null,
    difficulty:
      typeof question.difficulty === 'number' ? question.difficulty : undefined,
    options,
  };
}

export const toFeedback = (
  value: unknown,
  chosen: Feedback['chosen']
): Feedback => {
  const payload = value as Record<string, unknown>;
  return {
    chosen,
    ok: Boolean(payload.correct),
    correctId:
      typeof payload.correct_option_id === 'number'
        ? payload.correct_option_id
        : undefined,
    explanation:
      typeof payload.explanation === 'string' ? payload.explanation : undefined,
    timedOut: Boolean(payload.timed_out),
    knowledgeScore:
      typeof payload.knowledge_score === 'number'
        ? payload.knowledge_score
        : undefined,
    difficulty:
      typeof payload.difficulty === 'number' ? payload.difficulty : undefined,
  };
};

const toResultAnswer = (value: unknown): ResultAnswer => {
  const answer = value as Record<string, unknown>;
  return {
    question_id: number(answer.question_id, 'result.answers[].question_id'),
    prompt: text(answer.prompt, 'result.answers[].prompt'),
    explanation:
      typeof answer.explanation === 'string' ? answer.explanation : null,
    difficulty: number(answer.difficulty, 'result.answers[].difficulty'),
    mechanic: mechanic(answer.mechanic, 'result.answers[].mechanic'),
    image_url: typeof answer.image_url === 'string' ? answer.image_url : null,
    chosen_option_id:
      typeof answer.chosen_option_id === 'number'
        ? answer.chosen_option_id
        : null,
    chosen_text:
      typeof answer.chosen_text === 'string' ? answer.chosen_text : null,
    correct_option_id:
      typeof answer.correct_option_id === 'number'
        ? answer.correct_option_id
        : null,
    correct_text:
      typeof answer.correct_text === 'string' ? answer.correct_text : null,
    is_correct: Boolean(answer.is_correct),
    timed_out: Boolean(answer.timed_out),
  };
};

export const toProgressRows = (value: unknown): ProgressRow[] =>
  asArray(value, 'progress').map((item) => {
    const row = item as Record<string, unknown>;
    return {
      category_id: number(row.category_id, 'progress.category_id'),
      category_name: text(row.category_name, 'progress.category_name'),
      knowledge_score: number(row.knowledge_score, 'progress.knowledge_score'),
      current_difficulty: number(
        row.current_difficulty,
        'progress.current_difficulty'
      ),
      total_answered: number(row.total_answered, 'progress.total_answered'),
      total_correct: number(row.total_correct, 'progress.total_correct'),
      accuracy_percent: number(
        row.accuracy_percent,
        'progress.accuracy_percent'
      ),
      updated_at: text(row.updated_at, 'progress.updated_at'),
    };
  });

export const toAdaptationEvents = (value: unknown): AdaptationEventRow[] =>
  asArray(value, 'adaptation history').map((item) => {
    const row = item as Record<string, unknown>;
    return {
      id: number(row.id, 'adaptation.id'),
      category_id: number(row.category_id, 'adaptation.category_id'),
      category_name: text(row.category_name, 'adaptation.category_name'),
      old_score: number(row.old_score, 'adaptation.old_score'),
      new_score: number(row.new_score, 'adaptation.new_score'),
      old_difficulty: number(
        row.old_difficulty,
        'adaptation.old_difficulty'
      ),
      new_difficulty: number(
        row.new_difficulty,
        'adaptation.new_difficulty'
      ),
      reason: text(row.reason, 'adaptation.reason'),
      created_at: text(row.created_at, 'adaptation.created_at'),
    };
  });

export const toAttemptResult = (value: unknown): AttemptResult => {
  const result = value as Record<string, unknown>;
  const adaptation = (result.adaptation ?? {}) as Record<string, unknown>;
  return {
    attempt_id: number(result.attempt_id, 'result.attempt_id'),
    quiz_id: number(result.quiz_id, 'result.quiz_id'),
    title: text(result.title, 'result.title'),
    category_name:
      typeof result.category_name === 'string' ? result.category_name : null,
    completed: Boolean(result.completed),
    total_answered: number(result.total_answered, 'result.total_answered'),
    correct_answers: number(result.correct_answers, 'result.correct_answers'),
    score_percent: number(result.score_percent, 'result.score_percent'),
    answers: asArray(result.answers, 'result.answers').map(toResultAnswer),
    adaptation: {
      old_score: number(adaptation.old_score, 'adaptation.old_score'),
      new_score: number(adaptation.new_score, 'adaptation.new_score'),
      old_difficulty: number(
        adaptation.old_difficulty,
        'adaptation.old_difficulty'
      ),
      new_difficulty: number(
        adaptation.new_difficulty,
        'adaptation.new_difficulty'
      ),
      current_score: number(
        adaptation.current_score,
        'adaptation.current_score'
      ),
      current_difficulty: number(
        adaptation.current_difficulty,
        'adaptation.current_difficulty'
      ),
      next_difficulty: number(
        adaptation.next_difficulty,
        'adaptation.next_difficulty'
      ),
    },
  };
};
