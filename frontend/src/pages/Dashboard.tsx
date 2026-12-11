import { useStore } from '../hooks/useStore';
import { Remote } from '../components/Remote';
import { getCatalog } from '../services/quizService';
import { Chart, QuizCard } from '../components/ui';

export default function Dashboard() {
  const [{ name, results }] = useStore();

  const days = Array.from({ length: 7 }, (_, index) => {
    const date = new Date(Date.now() - (6 - index) * 864e5);
    return {
      x: date.toLocaleDateString('ru', { weekday: 'short' }),
      y: results.filter(
        (result) =>
          new Date(result.date).toDateString() === date.toDateString()
      ).length,
    };
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold">Здравствуйте, {name}</h1>
        <p className="mt-2 text-purple-200/70">
          Добро пожаловать в QuizForge! Выберите викторину и проверьте свои
          знания.
        </p>
      </div>

      <Chart title="Активность за 7 дней" data={days} />

      <section>
        <h2 className="mb-4 text-xl font-semibold">Рекомендуем</h2>
        <Remote load={getCatalog}>
          {({ quizzes }) => (
            <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
              {quizzes.slice(0, 10).map((quiz) => (
                <QuizCard key={quiz.id} quiz={quiz} />
              ))}
            </div>
          )}
        </Remote>
      </section>
    </div>
  );
}
