import { useState } from 'react';
import { useStore } from '../hooks/useStore';
import { getHistory, getProgress, resetAdaptation } from '../services/quizService';
import { AdaptationHistory, AdaptationProgress } from '../components/Adaptation';
import { History } from '../components/ui';

export default function Settings() {
  const [s, set] = useStore();
  const [name, setName] = useState(s.name);
  const [msg, setMsg] = useState(''), [err, setErr] = useState('');
  const [ask, setAsk] = useState(false), [ver, setVer] = useState(0), [busy, setBusy] = useState(false);

  const reset = async () => {
    if (!ask) return setAsk(true);
    setBusy(true); setMsg(''); setErr('');
    try {
      await resetAdaptation();
      setVer(v => v + 1);
      setMsg('Адаптация сброшена: score 50, сложность 1, события удалены.');
    } catch (e) {
      setErr((e as Error).message);
    } finally {
      setBusy(false);
      setAsk(false);
    }
  };

  return (
    <div className="space-y-5">
      <h1 className="text-3xl font-bold">Настройки</h1>
      <div className="card space-y-3">
        <label className="block">Имя
          <input className="field" value={name} onChange={e => setName(e.target.value)} />
        </label>
        <button className="btn" disabled={!name.trim()} onClick={() => { set({ ...s, name: name.trim() }); setMsg('Имя сохранено в этом браузере.'); }}>Сохранить</button>
        {msg && <span role="status" className="text-sm text-emerald-600">{msg}</span>}
        {err && <span role="alert" className="text-sm text-rose-600">{err}</span>}
      </div>
      <div key={ver} className="space-y-5">
        <AdaptationProgress load={getProgress} />
        <AdaptationHistory load={getHistory} />
      </div>
      <div>
        <button className="btn" disabled={busy} onClick={() => void reset()}>{busy ? 'Сбрасываем…' : ask ? 'Подтвердить сброс' : 'Сбросить адаптацию'}</button>
        {ask && !busy && <button className="ml-3" onClick={() => setAsk(false)}>Отмена</button>}
        <p className="mt-2 text-xs text-slate-500">Сброс возвращает score 50 и сложность 1, но не удаляет завершённые попытки и ответы.</p>
      </div>
      <History items={s.results} />
    </div>
  );
}
