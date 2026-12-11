import { NavLink, Route, Routes, useLocation } from 'react-router-dom';
import { motion } from 'framer-motion';
import {
  BarChart3,
  Compass,
  Home,
  Settings as Cog,
  WandSparkles,
} from 'lucide-react';
import Dashboard from './pages/Dashboard';
import Explore from './pages/Explore';
import Quiz from './pages/Quiz';
import Results from './pages/Results';
import Analytics from './pages/Analytics';
import Settings from './pages/Settings';
import Factory from './pages/Factory';

const nav = [
  ['/', 'Главная', Home],
  ['/explore', 'Каталог', Compass],
  ['/factory', 'Фабрика', WandSparkles],
  ['/analytics', 'Аналитика', BarChart3],
  ['/settings', 'Настройки', Cog],
] as const;

export default function App() {
  const { pathname } = useLocation();

  return (
    <div className="md:pl-56">
      <nav className="fixed inset-x-0 bottom-0 z-10 flex justify-around border-t bg-white p-2 md:right-auto md:top-0 md:w-56 md:flex-col md:justify-start md:gap-1 md:border-r md:p-4">
        <b className="hidden p-3 text-xl text-indigo-600 md:block">QuizForge</b>
        {nav.map(([to, label, Icon]) => (
          <NavLink
            key={to}
            to={to}
            className={({ isActive }) =>
              'flex flex-col items-center gap-1 rounded-xl p-2 text-xs md:flex-row md:gap-3 md:p-3 md:text-sm ' +
              (isActive
                ? 'bg-indigo-50 text-indigo-700'
                : 'text-slate-500')
            }
          >
            <Icon size={18} />
            {label}
          </NavLink>
        ))}
      </nav>

      <motion.main
        key={pathname}
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        className="mx-auto flex max-w-5xl flex-col gap-5 p-5 pb-28 md:p-10"
      >
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/explore" element={<Explore />} />
          <Route path="/factory" element={<Factory />} />
          <Route path="/quiz/:id" element={<Quiz />} />
          <Route path="/results/:id" element={<Results />} />
          <Route path="/analytics" element={<Analytics />} />
          <Route path="/settings" element={<Settings />} />
          <Route path="*" element={<Dashboard />} />
        </Routes>
      </motion.main>
    </div>
  );
}
