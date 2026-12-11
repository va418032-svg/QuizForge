import { useCallback, useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import * as api from '../services/quizService';
import { useStore } from './useStore';
import type { Entry, Feedback, Question, Quiz } from '../types';

interface Run {
  attempt: string;
  q: Question | null;
  fb: Feedback | null;
  log: Entry[];
  startedAt: number;
}

const errorText = (error: unknown) => {
  const value = error as { message?: string; problems?: string[] };
  if (value?.problems?.length) {
    return `${value.message ?? 'Запрос отклонён.'} ${value.problems.join(' ')}`;
  }
  return value?.message || 'Не удалось выполнить действие. Повторите попытку.';
};

export function useQuiz(quiz: Quiz) {
  const key = `qf-attempt-${quiz.id}`;
  const [, set] = useStore();
  const nav = useNavigate();

  const [run, setRun] = useState<Run | null>(() => {
    try {
      const stored = JSON.parse(localStorage.getItem(key) || 'null') as Run | null;
      if (!stored?.attempt) return null;
      return {
        ...stored,
        log: Array.isArray(stored.log) ? stored.log : [],
        // A page reload should not instantly expire a blitz question.
        startedAt: stored.fb ? stored.startedAt || Date.now() : Date.now(),
      };
    } catch {
      return null;
    }
  });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [retry, setRetry] = useState<(() => void) | null>(null);
  const [now, setNow] = useState(Date.now());

  const runRef = useRef<Run | null>(run);
  const busyRef = useRef(false);
  const startedRef = useRef(false);

  const persist = useCallback(
    (next: Run) => {
      runRef.current = next;
      localStorage.setItem(key, JSON.stringify(next));
      setRun(next);
    },
    [key]
  );

  const begin = useCallback(async () => {
    setBusy(true);
    busyRef.current = true;
    setError('');
    setRetry(null);
    try {
      const attempt = await api.startAttempt(quiz.id, quiz.preview);
      const question = await api.nextQuestion(attempt);
      persist({
        attempt,
        q: question,
        fb: null,
        log: [],
        startedAt: Date.now(),
      });
      setNow(Date.now());
    } catch (e) {
      setError(errorText(e));
      setRetry(() => () => void begin());
    } finally {
      busyRef.current = false;
      setBusy(false);
    }
  }, [persist, quiz.id, quiz.preview]);

  useEffect(() => {
    if (!runRef.current && !startedRef.current) {
      startedRef.current = true;
      void begin();
    }
  }, [begin]);

  const answer = useCallback(
    async (optionId: string | number | null, timedOut = false) => {
      const current = runRef.current;
      if (!current?.q || current.fb || busyRef.current) return;
      setBusy(true);
      busyRef.current = true;
      setError('');
      setRetry(null);
      try {
        const feedback = await api.sendAnswer(
          current.attempt,
          current.q.id,
          optionId,
          timedOut
        );
        const latest = runRef.current;
        if (!latest) return;
        persist({
          ...latest,
          fb: feedback,
          log: [...latest.log, { question: latest.q as Question, feedback }],
        });
      } catch (e) {
        setError(errorText(e));
        setRetry(() => () => void answer(optionId, timedOut));
      } finally {
        busyRef.current = false;
        setBusy(false);
      }
    },
    [persist]
  );

  const finish = useCallback(
    async (current: Run) => {
      setBusy(true);
      busyRef.current = true;
      setError('');
      setRetry(null);
      try {
        const summary = await api.completeAttempt(current.attempt);
        set((state) => ({
          ...state,
          results: [
            {
              id: current.attempt,
              attemptId: summary.attempt_id,
              quizId: quiz.id,
              title: quiz.title,
              category: quiz.category,
              date: new Date().toISOString(),
              log: current.log,
              totalAnswered: summary.total_answered,
              correctAnswers: summary.correct_answers,
              scorePercent: summary.score_percent,
            },
            ...state.results.filter(
              (result) => result.attemptId !== summary.attempt_id
            ),
          ],
        }));
        localStorage.removeItem(key);
        nav(`/results/${current.attempt}`);
      } catch (e) {
        setError(errorText(e));
        setRetry(() => () => void finish(current));
      } finally {
        busyRef.current = false;
        setBusy(false);
      }
    },
    [key, nav, quiz.category, quiz.id, quiz.title, set]
  );

  const next = useCallback(async () => {
    const current = runRef.current;
    if (!current) return;
    setBusy(true);
    busyRef.current = true;
    setError('');
    setRetry(null);
    try {
      const question = await api.nextQuestion(current.attempt);
      if (question) {
        persist({ ...current, q: question, fb: null, startedAt: Date.now() });
        setNow(Date.now());
      } else {
        await finish(current);
      }
    } catch (e) {
      setError(errorText(e));
      setRetry(() => () => void next());
    } finally {
      busyRef.current = false;
      setBusy(false);
    }
  }, [finish, persist]);

  const restart = useCallback(() => {
    localStorage.removeItem(key);
    runRef.current = null;
    setRun(null);
    setError('');
    setRetry(null);
    startedRef.current = false;
    void begin();
  }, [begin, key]);

  const limit =
    quiz.mechanic === 'blitz' ? Math.max(0, quiz.time_limit_seconds) : 0;

  useEffect(() => {
    if (!limit || !run?.q || run.fb) return;
    setNow(Date.now());
    const timer = window.setInterval(() => setNow(Date.now()), 250);
    return () => window.clearInterval(timer);
  }, [limit, run?.q?.id, run?.fb]);

  const remaining =
    limit && run?.q && !run.fb
      ? Math.max(
          0,
          limit - Math.floor((now - (run.startedAt || now)) / 1000)
        )
      : null;

  useEffect(() => {
    if (remaining === 0 && runRef.current?.q && !runRef.current.fb) {
      void answer(null, true);
    }
  }, [remaining, answer]);

  return {
    run,
    busy,
    error,
    retry,
    remaining,
    limit,
    answer,
    next,
    restart,
  };
}
