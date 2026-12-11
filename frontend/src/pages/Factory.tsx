import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  ArrowLeft,
  BookOpen,
  CheckCircle2,
  CircleAlert,
  Eye,
  ExternalLink,
  Image as ImageIcon,
  Loader2,
  RefreshCw,
  Sparkles,
  Timer,
  WandSparkles,
} from 'lucide-react';
import {
  getTopics,
  refreshTopics,
  getSources,
  getFactoryQuizzes,
  generateQuizzes,
  getEditorQuiz,
  saveQuestion,
  markReady,
} from '../services/factoryService';
import type {
  Topic,
  Source,
  FactoryQuiz,
  EditorQuiz,
  EditorQuestion,
} from '../services/factoryService';
const mechanicLabel = (mechanic: string) => {
  if (mechanic === 'image_guess') return 'Угадай по изображению';
  if (mechanic === 'true_false') return 'Верно или неверно';
  if (mechanic === 'blitz') return 'Блиц с таймером';
  return 'Выбор ответа';
};

const sourceTypeLabel = (type: string) => {
  if (type === 'trend_index') return 'Показатель популярности';
  if (type === 'media') return 'Файл изображения';
  return 'Статья Wikipedia';
};

function ImagePreview({ src, attribution }: { src: string; attribution?: string | null }) {
  const [failed, setFailed] = useState(false);
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    setFailed(false);
    setAttempt(0);
  }, [src]);

  return (
    <div className="overflow-hidden rounded-xl border border-white/10 bg-black/20">
      {failed ? (
        <div role="alert" className="p-4 text-sm text-rose-200">
          <p>Не удалось загрузить изображение.</p>
          <p className="mt-1 text-xs text-rose-100/70">
            Проверьте подключение и повторите загрузку.
          </p>
          <button
            className="mt-2 rounded-lg bg-rose-500/20 px-3 py-2"
            onClick={() => {
              setFailed(false);
              setAttempt((value) => value + 1);
            }}
          >
            Повторить загрузку
          </button>
        </div>
      ) : (
        <div className="flex min-h-40 items-center justify-center">
          <img
            key={attempt}
            src={
              attempt
                ? `${src}${src.includes('?') ? '&' : '?'}retry=${attempt}`
                : src
            }
            alt="Изображение-загадка"
            className="max-h-64 w-full object-contain"
            onError={() => setFailed(true)}
          />
        </div>
      )}
      <p className="border-t border-white/5 px-3 py-2 text-xs text-slate-400">
        {attribution || 'Изображение из Wikimedia Commons'}
      </p>
    </div>
  );
}

function ErrorBox({
  message,
  problems,
  onRetry,
}: {
  message: string;
  problems: string[];
  onRetry: () => void;
}) {
  return (
    <div className="rounded-2xl border border-rose-300/30 bg-rose-500/10 p-4 text-rose-200">
      <div className="flex items-center gap-2 font-semibold">
        <CircleAlert size={18} /> Не удалось выполнить действие
      </div>
      <p className="mt-2 text-sm">{message}</p>
      {problems.length > 0 && (
        <ul className="mt-3 list-disc space-y-1 pl-5 text-sm">
          {problems.map((problem) => (
            <li key={problem}>{problem}</li>
          ))}
        </ul>
      )}
      <button
        className="mt-3 rounded-xl bg-rose-500/20 px-4 py-2 text-sm font-semibold"
        onClick={onRetry}
      >
        Повторить действие
      </button>
    </div>
  );
}

function QuestionEditor({
  question,
  onSaved,
}: {
  question: EditorQuestion;
  onSaved: () => void | Promise<void>;
}) {
  const [prompt, setPrompt] = useState(question.prompt);
  const [explanation, setExplanation] = useState(question.explanation || '');
  const [options, setOptions] = useState(question.options.map((option) => option.text));
  const [correct, setCorrect] = useState(
    question.options.findIndex((option) => option.is_correct)
  );
  const [verified, setVerified] = useState(question.verified);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    setPrompt(question.prompt);
    setExplanation(question.explanation || '');
    setOptions(question.options.map((option) => option.text));
    setCorrect(question.options.findIndex((option) => option.is_correct));
    setVerified(question.verified);
    setSaved(false);
    // Do not reset this card when a different question is saved and the
    // parent reloads the whole editor payload.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [question.id]);

  // Any content change invalidates the confirmation. The editor has to tick
  // the checkbox again before the question can make the quiz ready.
  const touch = () => {
    setVerified(false);
    setSaved(false);
  };

  const save = async () => {
    setBusy(true);
    setError('');
    setSaved(false);
    try {
      await saveQuestion(question.id, {
        prompt,
        explanation,
        options,
        correct_index: correct,
        verified,
      });
      setSaved(true);
      await onSaved();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  };

  const canSave =
    prompt.trim().length >= 8 &&
    explanation.trim().length >= 5 &&
    options.length >= 2 &&
    options.length <= 6 &&
    options.every((option) => option.trim()) &&
    correct >= 0;

  return (
    <article className="space-y-4 rounded-2xl border border-violet-300/15 bg-[#211a30] p-5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="text-xs font-bold uppercase tracking-wider text-violet-300">
          Вопрос #{question.id} · сложность {question.difficulty}/5 ·{' '}
          {mechanicLabel(question.mechanic)}
        </span>
        <span
          className={`rounded-full px-3 py-1 text-xs ${
            verified
              ? 'bg-emerald-500/15 text-emerald-300'
              : 'bg-amber-500/15 text-amber-200'
          }`}
        >
          {verified ? 'Факт подтверждён' : 'Требует проверки'}
        </span>
      </div>

      {question.image_url && (
        <ImagePreview
          src={question.image_url}
          attribution={question.image_attribution}
        />
      )}

      <label className="block text-sm font-semibold">
        Текст вопроса
        <textarea
          className="field mt-2 min-h-24 w-full"
          value={prompt}
          onChange={(e) => {
            setPrompt(e.target.value);
            touch();
          }}
        />
      </label>

      <div className="grid gap-3 sm:grid-cols-2">
        {options.map((value, index) => (
          <label key={index} className="block text-sm">
            Вариант {String.fromCharCode(65 + index)}
            <div className="mt-1 flex gap-2">
              <input
                className="field min-w-0 flex-1"
                value={value}
                onChange={(e) => {
                  setOptions((items) =>
                    items.map((item, itemIndex) =>
                      itemIndex === index ? e.target.value : item
                    )
                  );
                  touch();
                }}
              />
              <button
                type="button"
                title="Правильный ответ"
                onClick={() => {
                  setCorrect(index);
                  touch();
                }}
                className={`rounded-lg px-3 ${
                  correct === index
                    ? 'bg-emerald-500 text-white'
                    : 'bg-white/5 text-slate-400'
                }`}
              >
                {correct === index ? '✓' : '○'}
              </button>
            </div>
          </label>
        ))}
      </div>

      {question.mechanic === 'true_false' && (
        <p className="rounded-xl border border-violet-300/20 bg-violet-500/10 p-3 text-xs text-violet-100">
          Механика «верно/неверно»: оставьте два варианта «Верно» и «Неверно»
          и отметьте правильный. Первый вариант в плеере получит значок ✓.
        </p>
      )}

      <label className="block text-sm font-semibold">
        Пояснение
        <textarea
          className="field mt-2 min-h-20 w-full"
          value={explanation}
          onChange={(e) => {
            setExplanation(e.target.value);
            touch();
          }}
        />
      </label>

      <div className="rounded-xl bg-black/15 p-3">
        <p className="mb-2 text-xs font-bold uppercase tracking-wide text-slate-400">
          Источники вопроса
        </p>
        {question.sources.length ? (
          question.sources.map((source) => (
            <div key={source.id} className="border-t border-white/5 py-2 first:border-0 first:pt-0">
              <a
                href={source.url}
                target="_blank"
                rel="noreferrer"
                className="flex items-center gap-2 text-sm text-violet-200 hover:underline"
              >
                <BookOpen size={14} />
                <span>
                  {source.publisher}: {source.title}
                </span>
                <ExternalLink size={12} />
              </a>
              <p className="mt-1 text-[11px] uppercase tracking-wide text-slate-500">
                {sourceTypeLabel(source.type)}
              </p>
              {source.quote ? (
                <p className="mt-1 text-xs italic text-slate-300">
                  «{source.quote}»
                </p>
              ) : source.excerpt ? (
                <p className="mt-1 text-xs text-slate-400">{source.excerpt}</p>
              ) : null}
            </div>
          ))
        ) : (
          <p className="text-sm text-rose-300">
            Источники не привязаны. Опросник нельзя отметить готовым.
          </p>
        )}
      </div>

      <label className="flex cursor-pointer items-start gap-3 text-sm text-slate-200">
        <input
          type="checkbox"
          checked={verified}
          onChange={(e) => {
            setVerified(e.target.checked);
            setSaved(false);
          }}
          className="mt-1"
        />
        <span>
          Я проверил формулировку, правильный ответ и источник. Любая правка
          текста снова снимает это подтверждение.
        </span>
      </label>

      <div className="flex flex-wrap items-center gap-3">
        <button
          disabled={busy || !canSave}
          onClick={() => void save()}
          className="rounded-xl bg-violet-600 px-4 py-2.5 text-sm font-bold text-white disabled:opacity-50"
        >
          {busy ? 'Сохраняем…' : 'Сохранить вопрос'}
        </button>
        {saved && (
          <span className="text-sm text-emerald-300">Изменения сохранены</span>
        )}
        {error && <span className="text-sm text-rose-300">{error}</span>}
      </div>
    </article>
  );
}

export default function Factory() {
  const [topics, setTopics] = useState<Topic[]>([]);
  const [topic, setTopic] = useState<Topic | null>(null);
  const [sources, setSources] = useState<Source[]>([]);
  const [quizzes, setQuizzes] = useState<FactoryQuiz[]>([]);
  const [editor, setEditor] = useState<EditorQuiz | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [problems, setProblems] = useState<string[]>([]);
  const [notice, setNotice] = useState('');
  const [retryAction, setRetryAction] = useState<(() => void) | null>(null);

  const fail = (e: unknown, retry: () => void) => {
    const value = e as { message?: string; problems?: string[] };
    setError(value.message || 'Не удалось выполнить действие.');
    setProblems(Array.isArray(value.problems) ? value.problems : []);
    setRetryAction(() => retry);
  };

  const loadTopics = async (force: boolean) => {
    setBusy(true);
    setError('');
    setProblems([]);
    setRetryAction(null);
    try {
      let data = force ? (await refreshTopics()).topics : await getTopics();
      if (!force && data.length && data.every((item) => item.source_mode === 'demo')) {
        try {
          data = (await refreshTopics()).topics;
          setNotice('Популярность обновлена по Wikimedia Pageviews.');
        } catch {
          setNotice(
            'Wikimedia Pageviews недоступен. Показан честный демо-режим без фиктивных чисел.'
          );
        }
      }
      setTopics(data);
      if (topic) {
        const fresh = data.find((item) => item.id === topic.id);
        if (fresh) setTopic(fresh);
      }
    } catch (e) {
      fail(e, () => void loadTopics(force));
    } finally {
      setBusy(false);
    }
  };

  useEffect(() => {
    void loadTopics(false);
  }, []);

  const choose = async (selected: Topic) => {
    setTopic(selected);
    setEditor(null);
    setSources([]);
    setQuizzes([]);
    setBusy(true);
    setError('');
    setProblems([]);
    setRetryAction(null);
    try {
      const [topicSources, topicQuizzes] = await Promise.all([
        getSources(selected.id),
        getFactoryQuizzes(selected.id),
      ]);
      setSources(topicSources);
      setQuizzes(topicQuizzes);
    } catch (e) {
      fail(e, () => void choose(selected));
    } finally {
      setBusy(false);
    }
  };

  const generate = async () => {
    if (!topic) return;
    setBusy(true);
    setError('');
    setProblems([]);
    setNotice('');
    setRetryAction(null);
    try {
      const response = await generateQuizzes(topic.id);
      setQuizzes(await getFactoryQuizzes(topic.id));
      setNotice(response.message);
    } catch (e) {
      fail(e, () => void generate());
    } finally {
      setBusy(false);
    }
  };

  const openEditor = async (id: number) => {
    setBusy(true);
    setError('');
    setProblems([]);
    setRetryAction(null);
    try {
      setEditor(await getEditorQuiz(id));
    } catch (e) {
      fail(e, () => void openEditor(id));
    } finally {
      setBusy(false);
    }
  };

  const reloadEditor = async () => {
    if (!editor) return;
    setEditor(await getEditorQuiz(editor.id));
    if (topic) {
      setQuizzes(await getFactoryQuizzes(topic.id));
    }
  };

  const ready = async () => {
    if (!editor) return;
    setBusy(true);
    setError('');
    setProblems([]);
    setNotice('');
    setRetryAction(null);
    try {
      await markReady(editor.id);
      setEditor(await getEditorQuiz(editor.id));
      if (topic) {
        setQuizzes(await getFactoryQuizzes(topic.id));
      }
      setNotice('Опросник прошёл проверку и опубликован в каталоге.');
    } catch (e) {
      fail(e, () => void ready());
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <p className="text-xs font-bold uppercase tracking-[.2em] text-violet-300">
            QUIZFORGE STUDIO
          </p>
          <h1 className="mt-2 text-3xl font-black text-white sm:text-4xl">
            Фабрика опросников
          </h1>
          <p className="mt-2 max-w-2xl text-sm text-slate-400">
            От трендовой темы и источников — к пяти непересекающимся форматам,
            редактуре и проверке перед публикацией.
          </p>
        </div>
        <button
          onClick={() => void loadTopics(true)}
          disabled={busy}
          className="inline-flex items-center gap-2 rounded-xl border border-violet-300/20 px-4 py-2.5 text-sm text-violet-100"
        >
          {busy ? (
            <Loader2 className="animate-spin" size={16} />
          ) : (
            <RefreshCw size={16} />
          )}
          Обновить темы
        </button>
      </header>

      {error && (
        <ErrorBox
          message={error}
          problems={problems}
          onRetry={() => retryAction?.()}
        />
      )}
      {notice && (
        <div
          role="status"
          className="rounded-xl border border-emerald-400/20 bg-emerald-500/10 p-3 text-sm text-emerald-200"
        >
          {notice}
        </div>
      )}

      {editor ? (
        <>
          <button
            onClick={() => setEditor(null)}
            className="inline-flex items-center gap-2 text-sm text-violet-200 hover:underline"
          >
            <ArrowLeft size={16} /> К списку опросников
          </button>

          <div className="rounded-2xl border border-violet-300/15 bg-[#211a30] p-5">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <p className="text-xs uppercase tracking-widest text-violet-300">
                  РЕДАКТОР ·{' '}
                  {editor.status === 'ready'
                    ? 'ОПУБЛИКОВАН'
                    : 'ЧЕРНОВИК'}
                </p>
                <h2 className="mt-1 text-2xl font-bold text-white">
                  {editor.title}
                </h2>
              </div>
              <div className="flex flex-wrap gap-2">
                <span className="rounded-full bg-violet-500/15 px-3 py-1 text-xs text-violet-200">
                  {editor.questions.length} вопросов
                </span>
                <span className="rounded-full bg-white/5 px-3 py-1 text-xs text-slate-300">
                  {mechanicLabel(editor.mechanic)}
                </span>
                {editor.mechanic === 'blitz' && (
                  <span className="inline-flex items-center gap-1 rounded-full bg-amber-500/15 px-3 py-1 text-xs text-amber-200">
                    <Timer size={12} /> {editor.time_limit_seconds} сек
                  </span>
                )}
              </div>
            </div>
            <p className="mt-3 text-sm text-slate-400">{editor.generation_note}</p>
            <p className="mt-2 text-xs text-amber-200">
              Изменение вопроса сбрасывает статус готовности и скрывает
              опросник из каталога. Каждый факт подтверждается вручную.
            </p>
            <div className="mt-4 flex flex-wrap gap-3">
              <Link
                to={`/quiz/${editor.id}?preview=true`}
                className="inline-flex items-center gap-2 rounded-xl border border-violet-300/20 px-4 py-2.5 text-sm font-semibold text-violet-100 hover:bg-violet-500/10"
              >
                <Eye size={16} /> Открыть предпросмотр черновика
              </Link>
              {editor.status === 'ready' && (
                <Link
                  to={`/quiz/${editor.id}`}
                  className="inline-flex items-center gap-2 rounded-xl border border-emerald-300/20 px-4 py-2.5 text-sm font-semibold text-emerald-200 hover:bg-emerald-500/10"
                >
                  <CheckCircle2 size={16} /> Открыть в каталоге
                </Link>
              )}
            </div>
          </div>

          {editor.questions.length ? (
            <div className="space-y-4">
              {editor.questions.map((question) => (
                <QuestionEditor
                  key={question.id}
                  question={question}
                  onSaved={reloadEditor}
                />
              ))}
            </div>
          ) : (
            <div className="rounded-2xl border border-dashed border-violet-300/20 p-7 text-center text-sm text-slate-400">
              В этом опроснике нет вопросов. Вернитесь к генерации.
            </div>
          )}

          <div className="rounded-2xl border border-violet-300/20 bg-[#1d1729]/95 p-4 backdrop-blur">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <p className="font-bold text-white">Проверка готовности</p>
                <p className="text-xs text-slate-400">
                  Нужны подтверждение всех вопросов, привязанный источник у
                  каждого и проверяемое изображение у визуальных вопросов.
                </p>
              </div>
              <button
                disabled={busy || editor.status === 'ready'}
                onClick={() => void ready()}
                className="rounded-xl bg-emerald-600 px-5 py-3 text-sm font-bold text-white disabled:opacity-50"
              >
                {busy
                  ? 'Проверяем…'
                  : editor.status === 'ready'
                    ? 'Опубликован'
                    : 'Проверить и опубликовать'}
              </button>
            </div>
          </div>
        </>
      ) : !topic ? (
        <>
          <div className="flex items-center justify-between">
            <h2 className="text-xl font-bold text-white">Популярные темы</h2>
            {busy && (
              <span className="inline-flex items-center gap-2 text-xs text-slate-400">
                <Loader2 className="animate-spin" size={14} /> Загружаем
                источники…
              </span>
            )}
          </div>
          {!busy && !topics.length && !error && (
            <div className="rounded-2xl border border-white/10 p-8 text-center text-slate-400">
              Пока нет тем. Нажмите «Обновить темы».
            </div>
          )}
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
            {topics.map((item, index) => (
              <button
                key={item.id}
                onClick={() => void choose(item)}
                className="group rounded-2xl border border-violet-300/15 bg-[#211a30] p-5 text-left transition hover:-translate-y-1 hover:border-violet-300/40"
              >
                <div className="flex items-center justify-between">
                  <span className="rounded-lg bg-violet-500/15 px-3 py-1 text-xs font-bold text-violet-200">
                    ТЕМА {String(index + 1).padStart(2, '0')}
                  </span>
                  <span
                    className={`rounded-full px-2.5 py-1 text-[11px] ${
                      item.source_mode === 'live'
                        ? 'bg-emerald-500/15 text-emerald-300'
                        : 'bg-amber-500/15 text-amber-200'
                    }`}
                  >
                    {item.source_mode === 'live' ? 'Live-индекс' : 'Демо-режим'}
                  </span>
                </div>
                <h3 className="mt-5 text-xl font-bold text-white">
                  {item.title}
                </h3>
                <div className="mt-4 flex items-end justify-between">
                  <div>
                    <p className="text-xs text-slate-500">
                      Популярность · {item.metric_label}
                    </p>
                    <p className="mt-1 text-2xl font-black text-violet-200">
                      {item.popularity.toLocaleString('ru-RU')}
                    </p>
                  </div>
                  <WandSparkles
                    className="text-violet-300 transition group-hover:rotate-12"
                    size={26}
                  />
                </div>
                <p className="mt-3 line-clamp-2 text-xs leading-relaxed text-slate-400">
                  {item.popularity_reason}
                </p>
              </button>
            ))}
          </div>
        </>
      ) : (
        <>
          <button
            onClick={() => setTopic(null)}
            className="inline-flex items-center gap-2 text-sm text-violet-200 hover:underline"
          >
            <ArrowLeft size={16} /> Все темы
          </button>

          <div className="grid gap-5 lg:grid-cols-[1.1fr_.9fr]">
            <section className="rounded-2xl border border-violet-300/15 bg-[#211a30] p-5">
              <p className="text-xs font-bold uppercase tracking-widest text-violet-300">
                ВЫБРАННАЯ ТЕМА
              </p>
              <h2 className="mt-2 text-2xl font-black text-white">
                {topic.title}
              </h2>
              <p className="mt-2 text-sm text-slate-400">
                {topic.popularity_reason}
              </p>
              <div className="mt-4 flex flex-wrap gap-2">
                <span className="rounded-full bg-violet-500/15 px-3 py-1 text-xs text-violet-200">
                  Индекс: {topic.popularity.toLocaleString('ru-RU')}
                </span>
                <span className="rounded-full bg-white/5 px-3 py-1 text-xs text-slate-300">
                  {topic.source_mode === 'live'
                    ? `Данные ${topic.metric_label}`
                    : 'Честный демо-режим'}
                </span>
              </div>
              <button
                onClick={() => void generate()}
                disabled={busy}
                className="mt-6 inline-flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-violet-600 to-fuchsia-600 px-5 py-4 font-bold text-white disabled:opacity-50"
              >
                <Sparkles size={18} />
                {busy ? 'Создаём…' : 'Создать 5 опросников'}
              </button>
              <p className="mt-3 text-xs leading-relaxed text-slate-500">
                Генератор использует проверяемый локальный банк из 20 текстовых
                фактов и 5 визуальных загадок на тему. Пять форматов не
                пересекаются по вопросам; каждый факт редактор подтверждает до
                публикации.
              </p>
            </section>

            <section className="rounded-2xl border border-violet-300/15 bg-[#211a30] p-5">
              <h3 className="flex items-center gap-2 font-bold text-white">
                <BookOpen size={17} className="text-violet-300" /> Исходные
                материалы ({sources.length})
              </h3>
              <div className="mt-3 space-y-3">
                {sources.length ? (
                  sources.map((source) => (
                    <a
                      key={source.id}
                      href={source.url}
                      target="_blank"
                      rel="noreferrer"
                      className="block rounded-xl border border-white/5 bg-black/10 p-3 hover:border-violet-300/30"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="text-xs font-bold text-violet-200">
                          {source.publisher}
                        </span>
                        <ExternalLink
                          size={13}
                          className="shrink-0 text-slate-500"
                        />
                      </div>
                      <p className="mt-1 text-sm font-semibold text-slate-100">
                        {source.title}
                      </p>
                      <p className="mt-1 text-[11px] uppercase tracking-wide text-slate-500">
                        {sourceTypeLabel(source.type)}
                      </p>
                      <p className="mt-1 text-xs text-slate-400">
                        {source.excerpt}
                      </p>
                    </a>
                  ))
                ) : (
                  <p className="rounded-xl border border-dashed border-white/10 p-4 text-sm text-slate-400">
                    {busy
                      ? 'Загружаем материалы…'
                      : 'Источники не загружены. Нажмите «Обновить темы» или выберите тему снова.'}
                  </p>
                )}
              </div>
            </section>
          </div>

          <section className="space-y-3">
            <div className="flex items-center justify-between">
              <h3 className="text-xl font-bold text-white">
                Созданные опросники
              </h3>
              <span className="text-xs text-slate-400">
                {quizzes.length} из 5
              </span>
            </div>
            {quizzes.length ? (
              <div className="grid gap-3 sm:grid-cols-2">
                {quizzes.map((quiz, index) => (
                  <div
                    key={quiz.id}
                    className="rounded-2xl border border-violet-300/15 bg-[#211a30] p-4"
                  >
                    <div className="flex items-start justify-between gap-2">
                      <span className="rounded-lg bg-violet-500/15 px-2.5 py-1 text-xs text-violet-200">
                        ФОРМАТ {String(index + 1).padStart(2, '0')}
                      </span>
                      <span
                        className={`text-xs ${
                          quiz.status === 'ready'
                            ? 'text-emerald-300'
                            : 'text-amber-200'
                        }`}
                      >
                        {quiz.status === 'ready' ? 'Опубликован' : 'Черновик'}
                      </span>
                    </div>
                    <h4 className="mt-3 font-bold text-white">{quiz.title}</h4>
                    <p className="mt-1 flex items-center gap-1 text-xs text-slate-400">
                      {quiz.mechanic === 'image_guess' ? (
                        <ImageIcon size={13} />
                      ) : quiz.mechanic === 'blitz' ? (
                        <Timer size={13} />
                      ) : (
                        <CheckCircle2 size={13} />
                      )}
                      {mechanicLabel(quiz.mechanic)} · {quiz.question_count}{' '}
                      вопросов
                    </p>
                    <button
                      onClick={() => void openEditor(quiz.id)}
                      className="mt-4 w-full rounded-xl border border-violet-300/20 px-4 py-2.5 text-sm font-semibold text-violet-100 hover:bg-violet-500/10"
                    >
                      Открыть редактор →
                    </button>
                  </div>
                ))}
              </div>
            ) : (
              <div className="rounded-2xl border border-dashed border-violet-300/20 p-7 text-center text-sm text-slate-400">
                {busy
                  ? 'Создаём пять форматов…'
                  : 'Здесь появятся пять форматов после генерации.'}
              </div>
            )}
          </section>
        </>
      )}
    </div>
  );
}
