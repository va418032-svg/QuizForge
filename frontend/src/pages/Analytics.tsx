import { useStore } from '../hooks/useStore';
import { accuracy } from '../services/adaptive';
import { getHistory, getProgress } from '../services/quizService';
import {
  AdaptationHistory,
  AdaptationProgress,
} from '../components/Adaptation';
import { Chart, History } from '../components/ui';

export default function Analytics() {
  const [{ results }] = useStore();
  const chronological = [...results].reverse();
  const categories = [...new Set(results.map((result) => result.category))];

  return (
    <div className="space-y-5">
      <h1 className="text-3xl font-bold">Аналитика</h1>

      <div className="grid gap-4 lg:grid-cols-2">
        <Chart
          title="Точность по попыткам, %"
          data={chronological.map((result, index) => ({
            x: String(index + 1),
            y: accuracy([result]),
          }))}
        />
        <AdaptationHistory load={getHistory} />
      </div>

      <AdaptationProgress load={getProgress} />

      <div className="card">
        <h2 className="font-semibold">Знания по категориям</h2>
        {categories.map((category) => {
          const value = accuracy(
            results.filter((result) => result.category === category)
          );
          return (
            <div key={category} className="mt-3 text-sm">
              {category}: точность {value}%
              <div className="mt-1 h-2 rounded bg-white/10">
                <div
                  className="h-2 rounded bg-indigo-500"
                  style={{ width: `${value}%` }}
                />
              </div>
            </div>
          );
        })}
        {!results.length && (
          <p className="mt-2 text-sm text-slate-400">
            Пройдите викторину, чтобы увидеть точность по категориям.
          </p>
        )}
      </div>

      <History items={results} />
    </div>
  );
}
