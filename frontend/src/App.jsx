import React from 'react';
import { Routes, Route, NavLink } from 'react-router-dom';
import { Sprout, Droplets, CloudRain, Settings as SettingsIcon, LayoutDashboard } from 'lucide-react';
import Dashboard from './pages/Dashboard';
import Plants from './pages/Plants';
import History from './pages/History';
import Settings from './pages/Settings';

const navItems = [
  { to: '/', icon: LayoutDashboard, label: 'Dashboard' },
  { to: '/plants', icon: Sprout, label: 'Plants' },
  { to: '/history', icon: Droplets, label: 'History' },
  { to: '/settings', icon: SettingsIcon, label: 'Settings' },
];

export default function App() {
  return (
    <div className="min-h-screen flex flex-col">
      {/* Header */}
      <header className="bg-moss-800 text-moss-50 px-6 py-4">
        <div className="max-w-6xl mx-auto flex items-center justify-between">
          <div className="flex items-center gap-3">
            <CloudRain className="w-7 h-7 text-rain-200" />
            <h1 className="font-display text-2xl tracking-tight">Plant Watering Notifier</h1>
          </div>
          <nav className="flex gap-1">
            {navItems.map(({ to, icon: Icon, label }) => (
              <NavLink
                key={to}
                to={to}
                end={to === '/'}
                className={({ isActive }) =>
                  `flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition-colors
                   ${isActive ? 'bg-moss-600 text-white' : 'text-moss-200 hover:bg-moss-600/40'}`
                }
              >
                <Icon className="w-4 h-4" />
                <span className="hidden sm:inline">{label}</span>
              </NavLink>
            ))}
          </nav>
        </div>
      </header>

      {/* Main content */}
      <main className="flex-1 max-w-6xl mx-auto w-full px-6 py-8">
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/plants" element={<Plants />} />
          <Route path="/history" element={<History />} />
          <Route path="/settings" element={<Settings />} />
        </Routes>
      </main>
    </div>
  );
}
