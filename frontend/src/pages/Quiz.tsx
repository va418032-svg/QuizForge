import { useCallback, useEffect, useState } from 'react';
import { Link, useParams, useSearchParams } from 'react-router-dom';
import { getQuiz } from '../services/quizService';
import { useQuiz } from '../hooks/useQuiz';
import { Remote } from '../components/Remote';
import type { Quiz } from '../types';

function QuizImage({
  src,
  attribution,
}: {
  src: string;
  attribution?: string | null;
}) {
  const [failed, setFailed] = useState(false);
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    setFailed(false);
    setAttempt(0);
  }, [src]);

  const retry = () => {
    setFailed(false);
    setAttempt((value) => value + 1);
  };

  if (failed) {
    return (
      <div
        role="alert"
        className="mb-5 rounded-2xl border border-rose-400/30 bg-rose-500/10 p-4 text-sm text-rose-200"
      >
        <p className="font-semibold">Не удалось загрузить изображение</p>
        <p className="mt-1 text-xs text-rose-100/70">
          Проверьте подключение или повторите загрузку. Вопрос останется
          доступным.
        </p>
        <button
          onClick={retry}
          className="mt-3 rounded-lg bg-rose-500/20 px-3 py-2 font-semibold"
        >
          Повторить загрузку
        </button>
      </div>
    );
  }

  return (
    <figure className="mb-5 overflow-hidden rounded-2xl border border-violet-300/20 bg-black/20">
      <div className="flex max-h-80 min-h-40 items-center justify-center bg-black/25">
        <img
          key={attempt}
          src={
            attempt
              ? `${src}${src.includes('?') ? '&' : '?'}retry=${attempt}`
              : src
          }
          alt="Изображение-загадка"
          className="max-h-80 w-full object-contain"
          onError={() => setFailed(true)}
        />
      </div>
      <figcaption className="border-t border-white/5 px-3 py-2 text-xs text-violet-200/80">
        <span className="font-semibold">Угадай по изображению</span>
        {attribution ? <span className="ml-2 text-slate-400">{attribution}</span> : null}
      </figcaption>
    </figure>
  );
}

function Run({ quiz }: { quiz: Quiz }) {
  const { run, busy, error, retry, remaining, limit, answer, next, restart } =
    useQuiz(quiz);

  const q = run?.q ?? null;
  const fb = run?.fb ?? null;
  const log = run?.log ?? [];

  const number = log.length + (fb ? 0 : 1);
  const total = quiz.total ?? (log.length + (q ? 1 : 0));
  const progress = total ? Math.min(100, (log.length / total) * 100) : 0;
  const timedOut = remaining === 0 && !fb;

  return (
    <div className="mx-auto w-full max-w-3xl space-y-6 py-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <p className="text-sm font-medium text-violet-300">
            QUIZFORGE / ОБУЧЕНИЕ
          </p>
          <h1 className="mt-1 text-xl font-bold text-white">{quiz.title}</h1>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {quiz.preview && (
            <span className="rounded-xl border border-amber-300/30 bg-amber-500/10 px-3 py-2 text-xs font-semibold text-amber-200">
              Предпросмотр черновика
            </span>
          )}
          <div className="rounded-xl border border-violet-400/20 bg-violet-500/10 px-4 py-2 text-sm font-semibold text-violet-200">
            Вопрос {number}
            {total ? ` из ${total}` : ''}
          </div>
        </div>
      </div>

      <div className="rounded-2xl border border-violet-400/15 bg-[#211a30] p-5">
        <div className="mb-3 flex justify-between text-sm">
          <span className="text-slate-300">Твой прогресс</span>
          <span className="font-bold text-violet-300">
            {Math.round(progress)}%
          </span>
        </div>

        <div className="h-3 overflow-hidden rounded-full bg-[#100d19]">
          <div
            className="h-full rounded-full bg-gradient-to-r from-violet-600 to-fuchsia-400 transition-all duration-500"
            style={{ width: `${progress}%` }}
          />
        </div>
      </div>

      {error && (
        <div
          className="rounded-2xl border border-rose-400/30 bg-rose-500/10 p-5 text-rose-200"
          role="alert"
        >
          <p className="font-bold">Не удалось выполнить действие</p>
          <p className="mt-2 text-sm">{error}</p>
          <div className="mt-4 flex flex-wrap gap-3">
            <button
              className="rounded-xl bg-violet-600 px-5 py-3 font-semibold text-white hover:bg-violet-500 disabled:opacity-50"
              disabled={busy}
              onClick={() => (retry ? retry() : restart())}
            >
              {busy ? 'Подождите…' : 'Повторить действие'}
            </button>
            <button
              className="rounded-xl border border-violet-300/30 px-5 py-3 font-semibold text-violet-100"
              onClick={restart}
            >
              Начать заново
            </button>
          </div>
        </div>
      )}

      {!run && busy && !error && (
        <div className="rounded-2xl border border-violet-400/20 bg-[#211a30] p-8 text-center text-violet-200">
          Загружаем викторину…
        </div>
      )}

      {run && !q && !fb && !error && (
        <div className="rounded-2xl border border-amber-300/30 bg-amber-500/10 p-6 text-amber-100">
          <p className="font-bold">В этом опроснике пока нет доступных вопросов.</p>
          <p className="mt-2 text-sm text-amber-100/80">
            Вернитесь в редактор и проверьте состав опросника.
          </p>
          <Link className="btn mt-4 inline-block" to="/factory">
            Открыть редактор
          </Link>
        </div>
      )}

      {q && (
        <div className="space-y-5">
          {limit > 0 && remaining !== null && (
            <div
              className={`rounded-2xl border p-4 ${
                remaining <= 5
                  ? 'border-rose-400/40 bg-rose-500/10 text-rose-100'
                  : 'border-violet-400/25 bg-violet-500/10 text-violet-100'
              }`}
              role="timer"
              aria-live="polite"
            >
              <div className="flex items-center justify-between gap-3 text-sm font-semibold">
                <span>Блиц · время на ответ</span>
                <span className="text-lg">{remaining} сек</span>
              </div>
              <div className="mt-2 h-2 overflow-hidden rounded-full bg-black/30">
                <div
                  className={`h-full rounded-full transition-all duration-300 ${
                    remaining <= 5 ? 'bg-rose-400' : 'bg-fuchsia-400'
                  }`}
                  style={{ width: `${Math.max(0, (remaining / limit) * 100)}%` }}
                />
              </div>
              {timedOut && (
                <p className="mt-2 text-xs">Время вышло — отправляем ответ…</p>
              )}
            </div>
          )}

          <div className="rounded-3xl border border-violet-400/20 bg-gradient-to-br from-[#302344] to-[#211a30] p-6 shadow-xl sm:p-9">
            <div className="mb-5 inline-flex rounded-full bg-violet-500/15 px-4 py-2 text-xs font-bold tracking-wider text-violet-300">
              ВОПРОС {number}
              {q.difficulty ? ` · СЛОЖНОСТЬ ${q.difficulty}/5` : ''}
            </div>

            {q.image_url && (
              <QuizImage
                src={q.image_url}
                attribution={q.image_attribution}
              />
            )}
            <h2 className="text-2xl font-bold leading-relaxed text-white sm:text-3xl">
              {q.text}
            </h2>

            <p className="mt-4 text-sm text-slate-400">
              {q.mechanic === 'true_false'
                ? 'Решите, верно утверждение или нет.'
                : q.mechanic === 'blitz'
                  ? 'Блиц: выберите ответ, пока не вышло время.'
                  : 'Выберите один правильный вариант ответа.'}
            </p>

            {q.selection_reason && (
              <p className="mt-3 rounded-xl bg-black/20 px-3 py-2 text-xs text-violet-200/80">
                Почему этот вопрос: {q.selection_reason}
              </p>
            )}
          </div>

          <div
            className={
              q.mechanic === 'true_false'
                ? 'grid gap-3 sm:grid-cols-2'
                : 'space-y-3'
            }
          >
            {q.options.map((option, index) => {
              const chosen = option.id === fb?.chosen;
              const correct =
                fb?.correctId !== undefined && option.id === fb.correctId;
              const isCorrect = correct || (chosen && fb?.ok === true);
              const isWrong = chosen && fb?.ok === false;

              let style =
                'border-violet-400/20 bg-[#211a30] hover:border-violet-400/60 hover:bg-[#302344]';

              if (fb) {
                if (isCorrect) {
                  style = 'border-emerald-400 bg-emerald-500/15';
                } else if (isWrong) {
                  style = 'border-rose-400 bg-rose-500/15';
                } else {
                  style = 'border-violet-400/10 bg-[#1b1725] opacity-60';
                }
              }

              return (
                <button
                  key={option.id}
                  type="button"
                  disabled={busy || !!fb || timedOut}
                  onClick={() => void answer(option.id)}
                  className={`flex w-full items-center gap-4 rounded-2xl border p-5 text-left transition-all duration-200 disabled:cursor-default ${style}`}
                >
                  <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-violet-500/15 font-bold text-violet-300">
                    {q.mechanic === 'true_false'
                      ? index === 0
                        ? '✓'
                        : '✕'
                      : String.fromCharCode(65 + index)}
                  </span>

                  <span className="flex-1 text-base font-semibold leading-relaxed text-white">
                    {option.text}
                  </span>

                  {isCorrect && (
                    <span className="shrink-0 text-xl font-bold text-emerald-300">
                      ✓
                    </span>
                  )}

                  {isWrong && (
                    <span className="shrink-0 text-xl font-bold text-rose-300">
                      ✕
                    </span>
                  )}
                </button>
              );
            })}
          </div>

          {fb && (
            <div
              className={`rounded-2xl border p-6 ${
                fb.ok === true
                  ? 'border-emerald-400/40 bg-emerald-500/10'
                  : fb.ok === false
                    ? 'border-rose-400/40 bg-rose-500/10'
                    : 'border-violet-400/30 bg-violet-500/10'
              }`}
            >
              <h3
                className={`text-xl font-bold ${
                  fb.ok === true
                    ? 'text-emerald-300'
                    : fb.ok === false
                      ? 'text-rose-300'
                      : 'text-violet-200'
                }`}
              >
                {fb.timedOut
                  ? 'Время вышло'
                  : fb.ok === true
                    ? '✓ Отлично! Правильный ответ'
                    : '✕ Пока неверно'}
              </h3>

              {fb.timedOut && (
                <p className="mt-1 text-sm text-rose-100/80">
                  Ответ не выбран, поэтому попытка засчитана как неверная.
                </p>
              )}

              {fb.explanation && (
                <div className="mt-4 rounded-xl bg-black/20 p-4">
                  <p className="mb-2 text-sm font-bold text-violet-200">
                    Объяснение
                  </p>
                  <p className="leading-relaxed text-slate-200">
                    {fb.explanation}
                  </p>
                </div>
              )}

              {fb.knowledgeScore !== undefined && (
                <p className="mt-4 text-xs text-slate-400">
                  Адаптация: score {Math.round(fb.knowledgeScore)}/100 ·
                  следующий уровень {fb.difficulty ?? '—'}/5
                </p>
              )}
            </div>
          )}
        </div>
      )}

      {run && (fb || !q) && q && (
        <button
          type="button"
          disabled={busy}
          onClick={() => void next()}
          className="w-full rounded-2xl bg-gradient-to-r from-violet-600 to-fuchsia-600 px-6 py-5 text-lg font-bold text-white shadow-lg shadow-violet-900/30 transition-all hover:brightness-110 disabled:opacity-50"
        >
          {busy
            ? 'Подождите…'
            : total && log.length >= total
              ? 'Завершить и посмотреть результат →'
              : 'Продолжить →'}
        </button>
      )}
    </div>
  );
}

export default function QuizPage() {
  const id = useParams().id!;
  const [params] = useSearchParams();
  const preview = params.get('preview') === 'true';
  const load = useCallback(() => getQuiz(id, preview), [id, preview]);

  return (
    <Remote key={`${id}-${preview}`} load={load}>
      {(quiz) => <Run quiz={quiz} />}
    </Remote>
  );
}
