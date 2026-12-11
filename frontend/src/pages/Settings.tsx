import { useState } from 'react';
import { useStore } from '../hooks/useStore';
import {
  getHistory,
  getProgress,
  resetAdaptation,
} from '../services/quizService';
import {
  AdaptationHistory,
  AdaptationProgress,
} from '../components/Adaptation';
import { History } from '../components/ui';

export default function Settings() {
  const [state, set] = useStore();
  const [name, setName] = useState(state.name);
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');
  const [confirming, setConfirming] = useState(false);
  const [version, setVersion] = useState(0);
  const [busy, setBusy] = useState(false);

  const reset = async () => {
    if (!confirming) {
      setConfirming(true);
      return;
    }

    setBusy(true);
    setMessage('');
    setError('');
    try {
      await resetAdaptation();
      setVersion((value) => value + 1);
      setMessage(
        'Адаптация сброшена: score 50, сложность 2, события удалены.'
      );
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
      setConfirming(false);
    }
  };

  const saveName = () => {
    set((current) => ({ ...current, name: name.trim() }));
    setError('');
    setMessage('Имя сохранено в этом браузере.');
  };

  return (
    <div className="space-y-5">
      <h1 className="text-3xl font-bold">Настройки</h1>

      <div className="card space-y-3">
        <label className="block">
          Имя
          <input
            className="field"
            value={name}
            onChange={(event) => setName(event.target.value)}
          />
        </label>
        <button
          type="button"
          className="btn"
          disabled={!name.trim()}
          onClick={saveName}
        >
          Сохранить
        </button>
        {message && (
          <span role="status" className="text-sm text-emerald-600">
            {message}
          </span>
        )}
        {error && (
          <span role="alert" className="text-sm text-rose-600">
            {error}
          </span>
        )}
      </div>

      <div key={version} className="space-y-5">
        <AdaptationProgress load={getProgress} />
        <AdaptationHistory load={getHistory} />
      </div>

      <div>
        <button
          type="button"
          className="btn"
          disabled={busy}
          onClick={() => void reset()}
        >
          {busy
            ? 'Сбрасываем…'
            : confirming
              ? 'Подтвердить сброс'
              : 'Сбросить адаптацию'}
        </button>
        {confirming && !busy && (
          <button
            type="button"
            className="ml-3"
            onClick={() => setConfirming(false)}
          >
            Отмена
          </button>
        )}
        <p className="mt-2 text-xs text-slate-500">
          Сброс возвращает score 50 и сложность 2, но не удаляет завершённые
          попытки и ответы.
        </p>
      </div>

      <History items={state.results} />
    </div>
  );
}
