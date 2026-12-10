import { Link, Navigate, useParams } from 'react-router-dom';
import { useStore } from '../hooks/useStore';
import { accuracy, score } from '../services/adaptive';
import { Stat } from '../components/ui';

export default function Results() {
  const [{ results }] = useStore(), { id } = useParams(), r = results.find(x => x.id === id);
  if (!r) return <Navigate to="/" />;

  const server = (r.server && typeof r.server === 'object' ? r.server : {}) as Record<string, unknown>;
  const answered = Number(server.total_answered ?? r.log.length);
  const correct = Number(server.correct_answers ?? score(r));
  const percent = Number(server.score_percent ?? accuracy([r]));
  const mistakes = r.log.filter(e => e.feedback.ok === false);

  return (
    <div className="space-y-5">
      <div>
        <p className="text-sm font-medium text-violet-300">QUIZFORGE / РЕЗУЛЬТАТ</p>
        <h1 className="mt-1 text-3xl font-bold">{r.title}</h1>
        <p className="mt-2 text-sm text-slate-400">Попытка сохранена на сервере. Итог рассчитан по фактическим ответам.</p>
      </div>

      <div className="grid gap-4 sm:grid-cols-3">
        <Stat label="Правильных ответов" value={`${correct} из ${answered}`} />
        <Stat label="Точность" value={`${Math.round(percent)}%`} />
        <Stat label="Ошибок" value={mistakes.length} />
      </div>

      <div className={`rounded-2xl border p-5 ${mistakes.length ? 'border-amber-400/30 bg-amber-500/10' : 'border-emerald-400/30 bg-emerald-500/10'}`}>
        <p className="font-bold text-white">{mistakes.length ? 'Есть что повторить' : 'Отличный результат — все ответы верные'}</p>
        <p className="mt-1 text-sm text-slate-300">
          {mistakes.length
            ? 'Ниже разобраны вопросы, где ответ был неверным, с правильным вариантом и пояснением.'
            : 'Можно выбрать другой формат на фабрике или пройти этот опросник ещё раз.'}
        </p>
      </div>

      <section className="space-y-3">
        <h2 className="text-xl font-semibold">Разбор ошибок</h2>
        {mistakes.length ? mistakes.map(({ question: q, feedback: f }) => (
          <div key={q.id} className="card">
            <b>{q.text}</b>
            <p className="mt-2 text-rose-600">Ваш ответ: {q.options.find(o => o.id === f.chosen)?.text ?? '—'}</p>
            <p className="text-emerald-700">Правильный ответ: {q.options.find(o => o.id === f.correctId)?.text ?? '—'}</p>
            {f.explanation && <p className="mt-2 text-sm text-slate-300">{f.explanation}</p>}
          </div>
        )) : <p className="card text-slate-400">Ошибок нет.</p>}
      </section>

      <div className="flex flex-wrap gap-3">
        <Link className="btn" to={'/quiz/' + r.quizId}>Пройти ещё раз</Link>
        <Link className="btn" to="/explore">Другой опросник</Link>
      </div>
    </div>
  );
}
