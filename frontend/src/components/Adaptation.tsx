import { Remote } from './Remote';
import type { AdaptationEventRow, ProgressRow } from '../types';

const formatDate = (value: string) =>
  new Date(value).toLocaleString('ru', {
    day: '2-digit',
    month: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
  });

export function AdaptationProgress({
  load,
}: {
  load: () => Promise<ProgressRow[]>;
}) {
  return (
    <section>
      <h2 className="mb-2 font-semibold">Параметры адаптации</h2>
      <Remote load={load}>
        {(rows) => {
          if (!rows.length) {
            return (
              <p className="card text-slate-400">
                Пока нет ответов. Пройдите опросник, и здесь появится прогресс.
              </p>
            );
          }
          return (
            <div className="grid gap-3 sm:grid-cols-2">
              {rows.map((row) => (
                <article key={row.category_id} className="card space-y-2">
                  <div className="flex items-start justify-between gap-2">
                    <b>{row.category_name}</b>
                    <span className="rounded-full bg-indigo-500/15 px-2 py-1 text-xs text-indigo-200">
                      Уровень {row.current_difficulty}/5
                    </span>
                  </div>
                  <p className="text-sm text-slate-500">
                    Score:{' '}
                    <b className="text-white">
                      {row.knowledge_score.toFixed(1)}
                    </b>{' '}
                    / 100
                  </p>
                  <div className="h-2 overflow-hidden rounded bg-white/10">
                    <div
                      className="h-2 rounded bg-indigo-500"
                      style={{
                        width: `${Math.max(
                          0,
                          Math.min(100, row.knowledge_score)
                        )}%`,
                      }}
                    />
                  </div>
                  <p className="text-xs text-slate-500">
                    Ответов: {row.total_answered} · правильных:{' '}
                    {row.total_correct} · точность: {row.accuracy_percent}%
                  </p>
                </article>
              ))}
            </div>
          );
        }}
      </Remote>
    </section>
  );
}

export function AdaptationHistory({
  load,
}: {
  load: () => Promise<AdaptationEventRow[]>;
}) {
  return (
    <section>
      <h2 className="mb-2 font-semibold">История изменений сложности</h2>
      <Remote load={load}>
        {(rows) => {
          if (!rows.length) {
            return (
              <p className="card text-slate-400">
                Событий адаптации пока нет. Они появляются после каждого ответа.
              </p>
            );
          }
          return (
            <div className="space-y-2">
              {rows.slice(0, 12).map((row) => (
                <article
                  key={row.id}
                  className="card flex flex-wrap items-center justify-between gap-3 py-3"
                >
                  <div>
                    <p className="text-sm font-semibold">
                      {row.category_name}
                    </p>
                    <p className="text-xs text-slate-500">{row.reason}</p>
                  </div>
                  <div className="text-right text-xs text-slate-500">
                    <p>
                      Сложность: {row.old_difficulty} → {row.new_difficulty}
                    </p>
                    <time dateTime={row.created_at}>
                      {formatDate(row.created_at)}
                    </time>
                  </div>
                </article>
              ))}
            </div>
          );
        }}
      </Remote>
    </section>
  );
}
