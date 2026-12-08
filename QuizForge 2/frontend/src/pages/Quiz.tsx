
import { useCallback, useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import { getQuiz } from '../services/quizService';
import { useQuiz } from '../hooks/useQuiz';
import { Remote } from '../components/Remote';
import type { Quiz } from '../types';


function QuizImage({src}:{src:string}) {
  const [failed,setFailed]=useState(false);
  const [attempt,setAttempt]=useState(0);
  useEffect(()=>{setFailed(false);setAttempt(0)},[src]);
  const retry=()=>{setFailed(false);setAttempt(v=>v+1)};
  if(failed)return <div role="alert" className="mb-5 rounded-2xl border border-rose-400/30 bg-rose-500/10 p-4 text-sm text-rose-200"><p className="font-semibold">Не удалось загрузить изображение</p><p className="mt-1 text-xs text-rose-100/70">Проверьте подключение или повторите загрузку.</p><button onClick={retry} className="mt-3 rounded-lg bg-rose-500/20 px-3 py-2 font-semibold">Повторить загрузку</button></div>;
  return <div className="mb-5 overflow-hidden rounded-2xl border border-violet-300/20"><img key={attempt} src={attempt?`${src}${src.includes('?')?'&':'?'}retry=${attempt}`:src} alt="Изображение-загадка" className="max-h-72 w-full object-cover" onError={()=>setFailed(true)}/><p className="bg-black/20 px-3 py-2 text-xs text-violet-200">Угадай по изображению</p></div>;
}

function Run({ quiz }: { quiz: Quiz }) {
  const { run, busy, error, left, answer, next, restart } = useQuiz(quiz);

  const q = run?.q ?? null;
  const fb = run?.fb ?? null;
  const log = run?.log ?? [];

  const n = log.length + (fb ? 0 : 1);
  const progress = quiz.total
    ? Math.min(100, (log.length / quiz.total) * 100)
    : 0;

  return (
    <div className="mx-auto w-full max-w-3xl space-y-6 py-6">

      <div className="flex items-center justify-between gap-4">
        <div>
          <p className="text-sm font-medium text-violet-300">
            QUIZFORGE / ОБУЧЕНИЕ
          </p>
          <h1 className="mt-1 text-xl font-bold text-white">
            {quiz.title}
          </h1>
        </div>

        <div className="rounded-xl border border-violet-400/20 bg-violet-500/10 px-4 py-2 text-sm font-semibold text-violet-200">
          Вопрос {n}{quiz.total ? ` из ${quiz.total}` : ''}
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
          <p className="font-bold">Не удалось продолжить викторину</p>
          <p className="mt-2 text-sm">{error}</p>
          <button
            className="mt-4 rounded-xl bg-violet-600 px-5 py-3 font-semibold text-white hover:bg-violet-500"
            onClick={restart}
          >
            Начать заново
          </button>
        </div>
      )}

      {!run && busy && !error && (
        <div className="rounded-2xl border border-violet-400/20 bg-[#211a30] p-8 text-center text-violet-200">
          Загружаем викторину…
        </div>
      )}

      {q && (
        <div className="space-y-5">

          <div className="rounded-3xl border border-violet-400/20 bg-gradient-to-br from-[#302344] to-[#211a30] p-6 shadow-xl sm:p-9">
            <div className="mb-5 inline-flex rounded-full bg-violet-500/15 px-4 py-2 text-xs font-bold tracking-wider text-violet-300">
              ВОПРОС {n}
            </div>

            {q.image_url && <QuizImage src={q.image_url}/> }
            <h2 className="text-2xl font-bold leading-relaxed text-white sm:text-3xl">
              {q.text}
            </h2>

            <p className="mt-4 text-sm text-slate-400">
              Выбери один правильный вариант ответа
            </p>
          </div>

          <div className="flex items-center justify-between rounded-2xl border border-violet-400/15 bg-[#211a30] px-5 py-4">
            <span className="text-sm text-slate-300">
              Время на ответ
            </span>
            <span className={`text-lg font-bold tabular-nums ${left <= 10 ? 'text-rose-400' : 'text-violet-300'}`}>
              {left ? `${left} сек.` : 'Время вышло'}
            </span>
          </div>

          <div className="space-y-3">
            {q.options.map((o, index) => {
              const chosen = o.id === fb?.chosen;
              const correct = fb?.correctId !== undefined &&
                o.id === fb.correctId;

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
                  key={o.id}
                  type="button"
                  disabled={busy || !!fb}
                  onClick={() => answer(o.id)}
                  className={`flex w-full items-center gap-4 rounded-2xl border p-5 text-left transition-all duration-200 disabled:cursor-default ${style}`}
                >
                  <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-violet-500/15 font-bold text-violet-300">
                    {String.fromCharCode(65 + index)}
                  </span>

                  <span className="flex-1 text-base font-semibold leading-relaxed text-white">
                    {o.text}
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
            <div className={`rounded-2xl border p-6 ${
              fb.ok === true
                ? 'border-emerald-400/40 bg-emerald-500/10'
                : fb.ok === false
                  ? 'border-rose-400/40 bg-rose-500/10'
                  : 'border-violet-400/30 bg-violet-500/10'
            }`}>
              <h3 className={`text-xl font-bold ${
                fb.ok === true
                  ? 'text-emerald-300'
                  : fb.ok === false
                    ? 'text-rose-300'
                    : 'text-violet-200'
              }`}>
                {fb.ok === true
                  ? '✓ Отлично! Правильный ответ'
                  : fb.ok === false
                    ? '✕ Пока неверно'
                    : 'Ответ принят'}
              </h3>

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
            </div>
          )}
        </div>
      )}

      {run && (fb || !q) && (
        <button
          type="button"
          disabled={busy}
          onClick={next}
          className="w-full rounded-2xl bg-gradient-to-r from-violet-600 to-fuchsia-600 px-6 py-5 text-lg font-bold text-white shadow-lg shadow-violet-900/30 transition-all hover:brightness-110 disabled:opacity-50"
        >
          {busy
            ? 'Подождите…'
            : q
              ? 'Продолжить →'
              : 'Завершить викторину →'}
        </button>
      )}

    </div>
  );
}

export default function QuizPage() {
  const id = useParams().id!;
  const load = useCallback(() => getQuiz(id), [id]);

  return (
    <Remote key={id} load={load}>
      {(quiz) => <Run quiz={quiz} />}
    </Remote>
  );
}
