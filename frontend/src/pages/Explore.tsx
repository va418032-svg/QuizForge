import { useState } from 'react';
import { getCatalog } from '../services/quizService';
import { Remote } from '../components/Remote';
import { QuizCard } from '../components/ui';

type Catalog = Awaited<ReturnType<typeof getCatalog>>;

function List({ categories, quizzes }: Catalog) {
  const [text, setText] = useState('');
  const [category, setCategory] = useState('');
  const [level, setLevel] = useState('');

  const levels = [
    ...new Set(
      quizzes.flatMap((quiz) =>
        quiz.level === undefined ? [] : [String(Math.round(quiz.level))]
      )
    ),
  ].sort();

  const list = quizzes.filter(
    (quiz) =>
      quiz.title.toLowerCase().includes(text.toLowerCase()) &&
      (!category || quiz.category === category) &&
      (!level || String(Math.round(quiz.level ?? 0)) === level)
  );

  return (
    <>
      <h1 className="text-3xl font-bold">Каталог</h1>

      <div className="grid gap-3 sm:grid-cols-3">
        <input
          className="field"
          placeholder="Поиск по названию"
          value={text}
          onChange={(event) => setText(event.target.value)}
        />
        <select
          className="field"
          value={category}
          onChange={(event) => setCategory(event.target.value)}
        >
          <option value="">Все категории</option>
          {categories.map((item) => (
            <option key={item.id}>{item.name}</option>
          ))}
        </select>
        <select
          className="field"
          value={level}
          onChange={(event) => setLevel(event.target.value)}
        >
          <option value="">Любая сложность</option>
          {levels.map((item) => (
            <option key={item}>{item}</option>
          ))}
        </select>
      </div>

      <div className="grid gap-4 md:grid-cols-3">
        {list.map((quiz) => (
          <QuizCard key={quiz.id} quiz={quiz} />
        ))}
      </div>
      {!list.length && <p>Ничего не найдено. Измените фильтры.</p>}
    </>
  );
}

export default function Explore() {
  return (
    <Remote load={getCatalog}>
      {({ categories, quizzes }) => (
        <List categories={categories} quizzes={quizzes} />
      )}
    </Remote>
  );
}
