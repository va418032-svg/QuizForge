import { Link } from 'react-router-dom';
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  Tooltip,
} from 'recharts';
import type { Quiz, Result } from '../types';

export const Stat = ({
  label,
  value,
}: {
  label: string;
  value: string | number;
}) => (
  <div className="card">
    <p className="text-sm text-slate-400">{label}</p>
    <p className="mt-2 text-3xl font-bold tracking-tight">{value}</p>
  </div>
);

const mechanicLabel = (mechanic: Quiz['mechanic']) => {
  if (mechanic === 'image_guess') return 'изображения';
  if (mechanic === 'true_false') return 'верно/неверно';
  if (mechanic === 'blitz') return 'блиц';
  return 'выбор ответа';
};

export const QuizCard = ({ quiz }: { quiz: Quiz }) => (
  <Link
    to={'/quiz/' + quiz.id}
    className="card block hover:border-indigo-400"
  >
    <p className="text-sm text-indigo-600">{quiz.category}</p>
    <h3 className="mt-1 text-lg font-semibold">{quiz.title}</h3>
    <p className="mt-3 text-sm text-slate-500">
      {mechanicLabel(quiz.mechanic)}
      {quiz.total ? ` · ${quiz.total} вопросов` : ''}
      {quiz.time_limit_seconds
        ? ` · ${quiz.time_limit_seconds} сек на ответ`
        : ''}
    </p>
    <p className="mt-1 text-sm text-slate-500">
      Сложность:{' '}
      {quiz.level === undefined
        ? 'не указана'
        : Number.isInteger(quiz.level)
          ? quiz.level
          : quiz.level.toFixed(1)}
    </p>
  </Link>
);

export const Chart = ({
  title,
  data,
}: {
  title: string;
  data: { x: string; y: number }[];
}) => (
  <div className="card">
    <h2 className="mb-3 font-semibold">{title}</h2>
    {data.length ? (
      <ResponsiveContainer width="100%" height={200}>
        <AreaChart data={data}>
          <XAxis dataKey="x" fontSize={12} />
          <YAxis width={30} fontSize={12} allowDecimals={false} />
          <Tooltip />
          <Area dataKey="y" name="Значение" stroke="#4f46e5" fill="#e0e7ff" />
        </AreaChart>
      </ResponsiveContainer>
    ) : (
      <p className="text-slate-500">
        Пройдите викторину, и здесь появится график.
      </p>
    )}
  </div>
);

export const History = ({ items }: { items: Result[] }) => (
  <div className="card">
    <h2 className="mb-2 font-semibold">Результаты в этом браузере</h2>
    {!items.length && <p className="text-slate-500">Пока нет результатов.</p>}
    {items.map((result) => (
      <Link
        key={`${result.id}-${result.date}`}
        to={'/results/' + result.id}
        className="flex justify-between gap-3 border-t py-3 text-sm"
      >
        <span>
          {result.title}
          <br />
          <span className="text-slate-500">
            {new Date(result.date).toLocaleDateString('ru')}
          </span>
        </span>
        <b>
          {result.correctAnswers}/{result.totalAnswered}
        </b>
      </Link>
    ))}
  </div>
);
