import { useCallback, useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { useStore } from '../hooks/useStore';
import { getAttemptResult } from '../services/quizService';
import type { AttemptResult } from '../types';
import { Stat } from '../components/ui';

const errorText = (error: unknown) =>
  (error as { message?: string })?.message ||
  'Не удалось загрузить результат с сервера.';

export default function Results() {
  const [{ results }, set] = useStore();
  const { id = '' } = useParams();
  const local = results.find(
    (result) => result.id === id || String(result.attemptId) === id
  );
  const [data, setData] = useState<AttemptResult | null>(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const result = await getAttemptResult(id);
      setData(result);
      set((state) => ({
        ...state,
        results: state.results.map((item) =>
          item.attemptId === result.attempt_id
            ? {
                ...item,
                totalAnswered: result.total_answered,
                correctAnswers: result.correct_answers,
                scorePercent: result.score_percent,
                title: result.title || item.title,
                category: result.category_name || item.category,
              }
            : item
        ),
      }));
    } catch (e) {
      setError(errorText(e));
    } finally {
      setLoading(false);
    }
  }, [id, set]);

  useEffect(() => {
    void load();
  }, [load]);

  if (loading) {
    return (
      <div className="card animate-pulse" role="status">
        Загружаем результат с сервера…
      </div>
    );
  }

  if (error || !data) {
    return (
      <div className="space-y-4">
        <div className="card border-rose-300/30 bg-rose-500/10 text-rose-100" role="alert">
          <p className="font-bold">Результат недоступен</p>
          <p className="mt-2 text-sm">{error || 'Попытка не найдена.'}</p>
          <button className="btn mt-4" onClick={() => void load()}>
            Повторить загрузку
          </button>
        </div>
        {local && (
          <div className="card">
            <p className="text-sm text-slate-400">Локальная копия результата</p>
            <h1 className="mt-1 text-2xl font-bold">{local.title}</h1>
            <p className="mt-2 text-sm">
              {local.correctAnswers} из {local.totalAnswered} ·{' '}
              {Math.round(local.scorePercent)}%
            </p>
          </div>
        )}
        <Link className="btn inline-block" to="/explore">
          Вернуться в каталог
        </Link>
      </div>
    );
  }

  const mistakes = data.answers.filter((answer) => !answer.is_correct);
  const adaptation = data.adaptation;

  return (
    <div className="space-y-5">
      <div>
        <p className="text-sm font-medium text-violet-300">
          QUIZFORGE / РЕЗУЛЬТАТ
        </p>
        <h1 className="mt-1 text-3xl font-bold">{data.title}</h1>
        <p className="mt-2 text-sm text-slate-400">
          {data.category_name ? `${data.category_name} · ` : ''}
          Попытка №{data.attempt_id}. Итог рассчитан сервером по сохранённым
          ответам.
        </p>
      </div>

      <div className="grid gap-4 sm:grid-cols-3">
        <Stat
          label="Правильных ответов"
          value={`${data.correct_answers} из ${data.total_answered}`}
        />
        <Stat label="Точность" value={`${Math.round(data.score_percent)}%`} />
        <Stat label="Ошибок" value={mistakes.length} />
      </div>

      <div
        className={`rounded-2xl border p-5 ${
          mistakes.length
            ? 'border-amber-400/30 bg-amber-500/10'
            : 'border-emerald-400/30 bg-emerald-500/10'
        }`}
      >
        <p className="font-bold text-white">
          {mistakes.length
            ? 'Есть что повторить'
            : 'Отличный результат — все ответы верные'}
        </p>
        <p className="mt-1 text-sm text-slate-300">
          {mistakes.length
            ? 'Ниже разобраны все вопросы: где ответ был неверным, показан правильный вариант и пояснение.'
            : 'Можно выбрать другой формат на фабрике или пройти этот опросник ещё раз.'}
        </p>
      </div>

      <section className="rounded-2xl border border-violet-300/15 bg-[#211a30] p-5">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <h2 className="text-xl font-semibold">Адаптация за попытку</h2>
            <p className="mt-1 text-sm text-slate-400">
              Сервер пересчитал score после каждого ответа и выбрал следующую
              сложность.
            </p>
          </div>
          <span className="rounded-full bg-violet-500/15 px-3 py-1 text-xs font-semibold text-violet-200">
            Сейчас: уровень {adaptation.current_difficulty}/5
          </span>
        </div>

        <div className="mt-4 grid gap-3 sm:grid-cols-2">
          <div className="rounded-xl bg-black/15 p-4">
            <p className="text-xs uppercase tracking-wide text-slate-400">
              Score
            </p>
            <p className="mt-2 text-2xl font-bold text-white">
              {adaptation.old_score.toFixed(1)} →{' '}
              <span className="text-violet-300">
                {adaptation.new_score.toFixed(1)}
              </span>
            </p>
            <p className="mt-1 text-xs text-slate-500">
              Текущий score категории: {adaptation.current_score.toFixed(1)}/100
            </p>
          </div>
          <div className="rounded-xl bg-black/15 p-4">
            <p className="text-xs uppercase tracking-wide text-slate-400">
              Сложность
            </p>
            <p className="mt-2 text-2xl font-bold text-white">
              {adaptation.old_difficulty} →{' '}
              <span className="text-violet-300">
                {adaptation.new_difficulty}
              </span>
            </p>
            <p className="mt-1 text-xs text-slate-500">
              Следующие вопросы выбираются около уровня{' '}
              {adaptation.next_difficulty}/5.
            </p>
          </div>
        </div>
      </section>

      <section className="space-y-3">
        <h2 className="text-xl font-semibold">Разбор ответов</h2>
        {data.answers.length ? (
          data.answers.map((answer, index) => (
            <article
              key={answer.question_id}
              className={`card border ${
                answer.is_correct
                  ? 'border-emerald-400/20'
                  : 'border-rose-400/30'
              }`}
            >
              <div className="flex flex-wrap items-start justify-between gap-2">
                <b className="max-w-3xl">
                  {index + 1}. {answer.prompt}
                </b>
                <span
                  className={`rounded-full px-2.5 py-1 text-xs font-semibold ${
                    answer.is_correct
                      ? 'bg-emerald-500/15 text-emerald-300'
                      : 'bg-rose-500/15 text-rose-300'
                  }`}
                >
                  {answer.is_correct ? 'Верно' : 'Неверно'}
                </span>
              </div>

              {answer.image_url && (
                <img
                  src={answer.image_url}
                  alt=""
                  className="mt-3 max-h-48 w-full rounded-xl bg-black/20 object-contain"
                />
              )}

              <p className="mt-2 text-sm text-rose-300">
                Ваш ответ:{' '}
                {answer.timed_out
                  ? 'время вышло'
                  : answer.chosen_text || '—'}
              </p>
              <p className="text-sm text-emerald-300">
                Правильный ответ: {answer.correct_text || '—'}
              </p>
              {answer.explanation && (
                <p className="mt-2 text-sm text-slate-300">
                  {answer.explanation}
                </p>
              )}
              <p className="mt-2 text-xs text-slate-500">
                Сложность {answer.difficulty}/5 · механика{' '}
                {answer.mechanic === 'image_guess'
                  ? 'угадывание по изображению'
                  : answer.mechanic === 'true_false'
                    ? 'верно/неверно'
                    : answer.mechanic === 'blitz'
                      ? 'блиц'
                      : 'выбор ответа'}
              </p>
            </article>
          ))
        ) : (
          <p className="card text-slate-400">В попытке нет сохранённых ответов.</p>
        )}
      </section>

      <div className="flex flex-wrap gap-3">
        <Link className="btn" to={`/quiz/${data.quiz_id}`}>
          Пройти ещё раз
        </Link>
        <Link className="btn" to="/explore">
          Другой опросник
        </Link>
      </div>
    </div>
  );
}
