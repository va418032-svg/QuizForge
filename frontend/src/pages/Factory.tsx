import { useEffect, useState } from 'react';
import { ArrowLeft, BookOpen, CheckCircle2, CircleAlert, ExternalLink, Image as ImageIcon, Loader2, RefreshCw, Sparkles, WandSparkles } from 'lucide-react';
import { getTopics, getSources, getFactoryQuizzes, generateQuizzes, getEditorQuiz, saveQuestion, markReady } from '../services/factoryService';
import type { Topic, Source, FactoryQuiz, EditorQuiz, EditorQuestion } from '../services/factoryService';

function ImagePreview({ src }: { src: string }) {
  const [failed, setFailed] = useState(false), [attempt, setAttempt] = useState(0);
  useEffect(() => { setFailed(false); setAttempt(0); }, [src]);
  return (
    <div className="overflow-hidden rounded-xl border border-white/10">
      {failed ? (
        <div role="alert" className="p-4 text-sm text-rose-200">
          <p>Не удалось загрузить изображение.</p>
          <p className="mt-1 text-xs text-rose-100/70">Проверьте подключение и повторите загрузку.</p>
          <button className="mt-2 rounded-lg bg-rose-500/20 px-3 py-2" onClick={() => { setFailed(false); setAttempt(v => v + 1); }}>Повторить загрузку</button>
        </div>
      ) : (
        <img
          key={attempt}
          src={attempt ? `${src}${src.includes('?') ? '&' : '?'}retry=${attempt}` : src}
          alt="Изображение-загадка"
          className="max-h-64 w-full object-cover"
          onError={() => setFailed(true)}
        />
      )}
      <p className="px-3 py-2 text-xs text-slate-400">Механика: угадывание по изображению · изображение из Wikimedia Commons</p>
    </div>
  );
}

function ErrorBox({ message, onRetry }: { message: string; onRetry: () => void }) {
  return (
    <div className="rounded-2xl border border-rose-300/30 bg-rose-500/10 p-4 text-rose-200">
      <div className="flex items-center gap-2 font-semibold"><CircleAlert size={18} /> Не удалось выполнить действие</div>
      <p className="mt-2 text-sm">{message}</p>
      <button className="mt-3 rounded-xl bg-rose-500/20 px-4 py-2 text-sm font-semibold" onClick={onRetry}>Повторить</button>
    </div>
  );
}

function QuestionEditor({ question, onSaved }: { question: EditorQuestion; onSaved: () => void | Promise<void> }) {
  const [prompt, setPrompt] = useState(question.prompt);
  const [explanation, setExplanation] = useState(question.explanation || '');
  const [options, setOptions] = useState(question.options.map(o => o.text));
  const [correct, setCorrect] = useState(question.options.findIndex(o => o.is_correct));
  const [verified, setVerified] = useState(question.verified);
  const [busy, setBusy] = useState(false), [error, setError] = useState(''), [saved, setSaved] = useState(false);

  useEffect(() => {
    setPrompt(question.prompt);
    setExplanation(question.explanation || '');
    setOptions(question.options.map(o => o.text));
    setCorrect(question.options.findIndex(o => o.is_correct));
    setVerified(question.verified);
  }, [question]);

  const save = async () => {
    setBusy(true); setError(''); setSaved(false);
    try {
      await saveQuestion(question.id, { prompt, explanation, options, correct_index: correct, verified });
      setSaved(true);
      await onSaved();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  };

  const canSave = !!prompt.trim() && options.length >= 2 && options.every(x => x.trim()) && correct >= 0;

  return (
    <article className="space-y-4 rounded-2xl border border-violet-300/15 bg-[#211a30] p-5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="text-xs font-bold uppercase tracking-wider text-violet-300">Вопрос #{question.id} · сложность {question.difficulty}/5</span>
        <span className={`rounded-full px-3 py-1 text-xs ${question.verified ? 'bg-emerald-500/15 text-emerald-300' : 'bg-amber-500/15 text-amber-200'}`}>{question.verified ? 'Факт подтверждён' : 'Требует проверки'}</span>
      </div>
      {question.image_url && <ImagePreview src={question.image_url} />}
      <label className="block text-sm font-semibold">Текст вопроса
        <textarea className="field mt-2 min-h-24 w-full" value={prompt} onChange={e => setPrompt(e.target.value)} />
      </label>
      <div className="grid gap-3 sm:grid-cols-2">
        {options.map((v, i) => (
          <label key={i} className="block text-sm">Вариант {String.fromCharCode(65 + i)}
            <div className="mt-1 flex gap-2">
              <input className="field min-w-0 flex-1" value={v} onChange={e => setOptions(a => a.map((x, j) => j === i ? e.target.value : x))} />
              <button type="button" title="Правильный ответ" onClick={() => setCorrect(i)} className={`rounded-lg px-3 ${correct === i ? 'bg-emerald-500 text-white' : 'bg-white/5 text-slate-400'}`}>{correct === i ? '✓' : '○'}</button>
            </div>
          </label>
        ))}
      </div>
      <label className="block text-sm font-semibold">Пояснение
        <textarea className="field mt-2 min-h-20 w-full" value={explanation} onChange={e => setExplanation(e.target.value)} />
      </label>
      <div className="rounded-xl bg-black/15 p-3">
        <p className="mb-2 text-xs font-bold uppercase tracking-wide text-slate-400">Источники вопроса</p>
        {question.sources.length ? question.sources.map(s => (
          <a key={s.id} href={s.url} target="_blank" rel="noreferrer" className="flex items-center gap-2 py-1 text-sm text-violet-200 hover:underline">
            <BookOpen size={14} /><span>{s.publisher}: {s.title}</span><ExternalLink size={12} />
          </a>
        )) : <p className="text-sm text-rose-300">Источники не привязаны. Опросник нельзя отметить готовым.</p>}
      </div>
      <label className="flex cursor-pointer items-start gap-3 text-sm text-slate-200">
        <input type="checkbox" checked={verified} onChange={e => setVerified(e.target.checked)} className="mt-1" />
        <span>Я проверил формулировку, правильный ответ и источник. Разрешаю отметить факт как подтверждённый.</span>
      </label>
      <div className="flex flex-wrap items-center gap-3">
        <button disabled={busy || !canSave} onClick={() => void save()} className="rounded-xl bg-violet-600 px-4 py-2.5 text-sm font-bold text-white disabled:opacity-50">{busy ? 'Сохраняем…' : 'Сохранить вопрос'}</button>
        {saved && <span className="text-sm text-emerald-300">Изменения сохранены</span>}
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
  const [notice, setNotice] = useState('');
  const [retryAction, setRetryAction] = useState<(() => void) | null>(null);

  const fail = (e: unknown, retry: () => void) => {
    setError((e as Error).message);
    setRetryAction(() => retry);
  };

  const loadTopics = async () => {
    setBusy(true); setError(''); setRetryAction(null);
    try {
      const data = await getTopics();
      setTopics(data);
      if (topic) {
        const fresh = data.find(x => x.id === topic.id);
        if (fresh) setTopic(fresh);
      }
    } catch (e) {
      fail(e, () => void loadTopics());
    } finally {
      setBusy(false);
    }
  };

  useEffect(() => { void loadTopics(); }, []);

  const choose = async (t: Topic) => {
    setTopic(t); setEditor(null); setSources([]); setQuizzes([]); setBusy(true); setError(''); setRetryAction(null);
    try {
      const [s, q] = await Promise.all([getSources(t.id), getFactoryQuizzes(t.id)]);
      setSources(s); setQuizzes(q);
    } catch (e) {
      fail(e, () => void choose(t));
    } finally {
      setBusy(false);
    }
  };

  const generate = async () => {
    if (!topic) return;
    setBusy(true); setError(''); setNotice(''); setRetryAction(null);
    try {
      const r = await generateQuizzes(topic.id);
      setQuizzes(await getFactoryQuizzes(topic.id));
      setNotice(r.message);
    } catch (e) {
      fail(e, () => void generate());
    } finally {
      setBusy(false);
    }
  };

  const openEditor = async (id: number) => {
    setBusy(true); setError(''); setRetryAction(null);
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
  };

  const ready = async () => {
    if (!editor) return;
    setBusy(true); setError(''); setNotice(''); setRetryAction(null);
    try {
      await markReady(editor.id);
      setEditor(await getEditorQuiz(editor.id));
      setNotice('Опросник прошёл проверку и готов к публикации. Внешняя публикация не выполняется.');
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
          <p className="text-xs font-bold uppercase tracking-[.2em] text-violet-300">QUIZFORGE STUDIO</p>
          <h1 className="mt-2 text-3xl font-black text-white sm:text-4xl">Фабрика опросников</h1>
          <p className="mt-2 max-w-2xl text-sm text-slate-400">От трендовой темы и источников — к пяти игровым форматам, редактуре и проверке перед публикацией.</p>
        </div>
        <button onClick={() => void loadTopics()} disabled={busy} className="inline-flex items-center gap-2 rounded-xl border border-violet-300/20 px-4 py-2.5 text-sm text-violet-100">
          <RefreshCw size={16} /> Обновить темы
        </button>
      </header>

      {error && <ErrorBox message={error} onRetry={() => retryAction?.()} />}
      {notice && <div role="status" className="rounded-xl border border-emerald-400/20 bg-emerald-500/10 p-3 text-sm text-emerald-200">{notice}</div>}

      {editor ? (
        <>
          <button onClick={() => setEditor(null)} className="inline-flex items-center gap-2 text-sm text-violet-200 hover:underline"><ArrowLeft size={16} /> К списку опросников</button>
          <div className="rounded-2xl border border-violet-300/15 bg-[#211a30] p-5">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <p className="text-xs uppercase tracking-widest text-violet-300">РЕДАКТОР · {editor.status === 'ready' ? 'ГОТОВ К ПУБЛИКАЦИИ' : 'ЧЕРНОВИК'}</p>
                <h2 className="mt-1 text-2xl font-bold text-white">{editor.title}</h2>
              </div>
              <span className="rounded-full bg-violet-500/15 px-3 py-1 text-xs text-violet-200">{editor.questions.length} вопросов</span>
            </div>
            <p className="mt-3 text-sm text-slate-400">{editor.generation_note}</p>
            <p className="mt-2 text-xs text-amber-200">Изменение вопроса сбрасывает статус готовности. Каждый факт подтверждается вручную.</p>
          </div>
          {editor.questions.length ? (
            <div className="space-y-4">{editor.questions.map(q => <QuestionEditor key={q.id} question={q} onSaved={reloadEditor} />)}</div>
          ) : (
            <div className="rounded-2xl border border-dashed border-violet-300/20 p-7 text-center text-sm text-slate-400">В этом опроснике нет вопросов. Вернитесь к генерации.</div>
          )}
          <div className="rounded-2xl border border-violet-300/20 bg-[#1d1729]/95 p-4 backdrop-blur">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <p className="font-bold text-white">Проверка готовности</p>
                <p className="text-xs text-slate-400">Нужны подтверждение всех 5 фактов и привязка источников.</p>
              </div>
              <button disabled={busy || editor.status === 'ready'} onClick={() => void ready()} className="rounded-xl bg-emerald-600 px-5 py-3 text-sm font-bold text-white disabled:opacity-50">{busy ? 'Проверяем…' : editor.status === 'ready' ? 'Готово к публикации' : 'Проверить и отметить готовым'}</button>
            </div>
          </div>
        </>
      ) : !topic ? (
        <>
          <div className="flex items-center justify-between">
            <h2 className="text-xl font-bold text-white">Популярные темы</h2>
            {busy && <span className="inline-flex items-center gap-2 text-xs text-slate-400"><Loader2 className="animate-spin" size={14} /> Загружаем источники…</span>}
          </div>
          {!busy && !topics.length && !error && <div className="rounded-2xl border border-white/10 p-8 text-center text-slate-400">Пока нет тем. Нажмите «Обновить темы».</div>}
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
            {topics.map((t, i) => (
              <button key={t.id} onClick={() => void choose(t)} className="group rounded-2xl border border-violet-300/15 bg-[#211a30] p-5 text-left transition hover:-translate-y-1 hover:border-violet-300/40">
                <div className="flex items-center justify-between">
                  <span className="rounded-lg bg-violet-500/15 px-3 py-1 text-xs font-bold text-violet-200">ТЕМА {String(i + 1).padStart(2, '0')}</span>
                  <span className={`rounded-full px-2.5 py-1 text-[11px] ${t.source_mode === 'live' ? 'bg-emerald-500/15 text-emerald-300' : 'bg-amber-500/15 text-amber-200'}`}>{t.source_mode === 'live' ? 'Live индекс' : 'Демо-режим'}</span>
                </div>
                <h3 className="mt-5 text-xl font-bold text-white">{t.title}</h3>
                <div className="mt-4 flex items-end justify-between">
                  <div>
                    <p className="text-xs text-slate-500">Популярность · Hacker News</p>
                    <p className="mt-1 text-2xl font-black text-violet-200">{t.popularity.toLocaleString('ru-RU')}</p>
                  </div>
                  <WandSparkles className="text-violet-300 transition group-hover:rotate-12" size={26} />
                </div>
                <p className="mt-3 line-clamp-2 text-xs leading-relaxed text-slate-400">{t.popularity_reason}</p>
              </button>
            ))}
          </div>
        </>
      ) : (
        <>
          <button onClick={() => setTopic(null)} className="inline-flex items-center gap-2 text-sm text-violet-200 hover:underline"><ArrowLeft size={16} /> Все темы</button>
          <div className="grid gap-5 lg:grid-cols-[1.1fr_.9fr]">
            <section className="rounded-2xl border border-violet-300/15 bg-[#211a30] p-5">
              <p className="text-xs font-bold uppercase tracking-widest text-violet-300">ВЫБРАННАЯ ТЕМА</p>
              <h2 className="mt-2 text-2xl font-black text-white">{topic.title}</h2>
              <p className="mt-2 text-sm text-slate-400">{topic.popularity_reason}</p>
              <div className="mt-4 flex flex-wrap gap-2">
                <span className="rounded-full bg-violet-500/15 px-3 py-1 text-xs text-violet-200">Индекс: {topic.popularity.toLocaleString('ru-RU')}</span>
                <span className="rounded-full bg-white/5 px-3 py-1 text-xs text-slate-300">{topic.source_mode === 'live' ? 'Данные Hacker News' : 'Резервные данные'}</span>
              </div>
              <button onClick={() => void generate()} disabled={busy} className="mt-6 inline-flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-violet-600 to-fuchsia-600 px-5 py-4 font-bold text-white disabled:opacity-50">
                <Sparkles size={18} />{busy ? 'Создаём…' : 'Создать 5 опросников'}
              </button>
              <p className="mt-3 text-xs leading-relaxed text-slate-500">Генератор использует проверяемый демонстрационный банк фактов и пять визуальных загадок. Это не LLM-генерация: редактор подтверждает каждый факт до статуса «Готов».</p>
            </section>
            <section className="rounded-2xl border border-violet-300/15 bg-[#211a30] p-5">
              <h3 className="flex items-center gap-2 font-bold text-white"><BookOpen size={17} className="text-violet-300" /> Исходные материалы ({sources.length})</h3>
              <div className="mt-3 space-y-3">
                {sources.length ? sources.map(s => (
                  <a key={s.id} href={s.url} target="_blank" rel="noreferrer" className="block rounded-xl border border-white/5 bg-black/10 p-3 hover:border-violet-300/30">
                    <div className="flex items-center justify-between gap-2"><span className="text-xs font-bold text-violet-200">{s.publisher}</span><ExternalLink size={13} className="shrink-0 text-slate-500" /></div>
                    <p className="mt-1 text-sm font-semibold text-slate-100">{s.title}</p>
                    <p className="mt-1 text-xs text-slate-400">{s.excerpt}</p>
                  </a>
                )) : <p className="rounded-xl border border-dashed border-white/10 p-4 text-sm text-slate-400">{busy ? 'Загружаем материалы…' : 'Источники не загружены. Нажмите «Обновить темы» или выберите тему снова.'}</p>}
              </div>
            </section>
          </div>
          <section className="space-y-3">
            <div className="flex items-center justify-between">
              <h3 className="text-xl font-bold text-white">Созданные опросники</h3>
              <span className="text-xs text-slate-400">{quizzes.length} из 5</span>
            </div>
            {quizzes.length ? (
              <div className="grid gap-3 sm:grid-cols-2">
                {quizzes.map((q, i) => (
                  <div key={q.id} className="rounded-2xl border border-violet-300/15 bg-[#211a30] p-4">
                    <div className="flex items-start justify-between gap-2">
                      <span className="rounded-lg bg-violet-500/15 px-2.5 py-1 text-xs text-violet-200">ФОРМАТ {String(i + 1).padStart(2, '0')}</span>
                      <span className={`text-xs ${q.status === 'ready' ? 'text-emerald-300' : 'text-amber-200'}`}>{q.status === 'ready' ? 'Готов' : 'Черновик'}</span>
                    </div>
                    <h4 className="mt-3 font-bold text-white">{q.title}</h4>
                    <p className="mt-1 flex items-center gap-1 text-xs text-slate-400">
                      {q.mechanic === 'image_guess' ? <ImageIcon size={13} /> : <CheckCircle2 size={13} />}
                      {q.mechanic === 'image_guess' ? 'Угадывание по изображению' : 'Выбор ответа'} · {q.question_count} вопросов
                    </p>
                    <button onClick={() => void openEditor(q.id)} className="mt-4 w-full rounded-xl border border-violet-300/20 px-4 py-2.5 text-sm font-semibold text-violet-100 hover:bg-violet-500/10">Открыть редактор →</button>
                  </div>
                ))}
              </div>
            ) : (
              <div className="rounded-2xl border border-dashed border-violet-300/20 p-7 text-center text-sm text-slate-400">{busy ? 'Создаём пять форматов…' : 'Здесь появятся пять форматов после генерации.'}</div>
            )}
          </section>
        </>
      )}
    </div>
  );
}
