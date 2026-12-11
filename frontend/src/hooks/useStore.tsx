import {
  createContext,
  useContext,
  useEffect,
  useState,
  type Dispatch,
  type ReactNode,
  type SetStateAction,
} from 'react';
import { initial } from '../services/adaptive';
import type { State } from '../types';

const Ctx = createContext<[State, Dispatch<SetStateAction<State>>]>([
  initial,
  () => undefined,
]);

function loadState(): State {
  try {
    const stored = localStorage.getItem('qf-api');
    return stored ? (JSON.parse(stored) as State) : initial;
  } catch {
    return initial;
  }
}

export function StoreProvider({ children }: { children: ReactNode }) {
  const [state, setState] = useState<State>(loadState);

  useEffect(() => {
    localStorage.setItem('qf-api', JSON.stringify(state));
  }, [state]);

  return <Ctx.Provider value={[state, setState]}>{children}</Ctx.Provider>;
}

export const useStore = () => useContext(Ctx);
