import React, { useEffect, useState } from 'react';
import { CloudRain, Droplets, Thermometer, Sprout, CheckCircle2, SkipForward } from 'lucide-react';
import { LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer } from 'recharts';
import { api } from '../api';

function StatCard({ icon: Icon, label, value, sub, color = 'text-moss-600' }) {
  return (
    <div className="bg-white rounded-2xl p-5 shadow-sm border border-moss-100">
      <div className="flex items-center gap-3 mb-2">
        <div className={`p-2 rounded-xl ${color} bg-opacity-10`}>
          <Icon className={`w-5 h-5 ${color}`} />
        </div>
        <span className="text-sm text-moss-400 font-medium">{label}</span>
      </div>
      <p className="text-2xl font-bold font-display">{value}</p>
      {sub && <p className="text-xs text-moss-400 mt-1">{sub}</p>}
    </div>
  );
}

export default function Dashboard() {
  const [weather, setWeather] = useState(null);
  const [plants, setPlants] = useState([]);
  const [logs, setLogs] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      api.getWeatherHistory(48),
      api.getPlants(),
      api.getWateringLog(7),
    ])
      .then(([w, p, l]) => {
        setWeather(w);
        setPlants(p);
        setLogs(l);
      })
      .catch(console.error)
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <Sprout className="w-8 h-8 text-moss-400 animate-pulse" />
      </div>
    );
  }

  const rainfallChart = (weather?.entries || [])
    .filter((e) => e.source === 'buienalarm')
    .map((e) => ({
      time: new Date(e.timestamp).toLocaleTimeString('nl-NL', { hour: '2-digit', minute: '2-digit' }),
      mm: e.rainfall_mm,
    }));

  const recentLogs = logs.slice(0, 10);
  const todayWatered = logs.filter(
    (l) => l.type === 'manual' && new Date(l.timestamp).toDateString() === new Date().toDateString()
  ).length;

  return (
    <div className="space-y-8">
      <div>
        <h2 className="font-display text-3xl mb-1">Dashboard</h2>
        <p className="text-moss-400">Garden overview & weather conditions</p>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard
          icon={Sprout}
          label="Total Plants"
          value={plants.length}
          color="text-moss-600"
        />
        <StatCard
          icon={CloudRain}
          label="Rain (48h)"
          value={`${weather?.total_rainfall_48h?.toFixed(1) || 0} mm`}
          color="text-rain-600"
        />
        <StatCard
          icon={Droplets}
          label="Forecast (24h)"
          value={`${weather?.forecast_next_24h_mm?.toFixed(1) || 0} mm`}
          color="text-rain-400"
        />
        <StatCard
          icon={CheckCircle2}
          label="Watered Today"
          value={todayWatered}
          color="text-moss-400"
        />
      </div>

      {/* Rainfall Chart */}
      {rainfallChart.length > 0 && (
        <div className="bg-white rounded-2xl p-6 shadow-sm border border-moss-100">
          <h3 className="font-display text-lg mb-4">Rainfall — Last 48 Hours</h3>
          <ResponsiveContainer width="100%" height={200}>
            <LineChart data={rainfallChart}>
              <XAxis dataKey="time" tick={{ fontSize: 11 }} interval="preserveStartEnd" />
              <YAxis tick={{ fontSize: 11 }} unit=" mm" />
              <Tooltip />
              <Line type="monotone" dataKey="mm" stroke="#5a94cc" strokeWidth={2} dot={false} />
            </LineChart>
          </ResponsiveContainer>
        </div>
      )}

      {/* Quick Actions */}
      <div className="flex gap-3">
        <button
          onClick={() => api.confirmAll().then(() => window.location.reload())}
          className="flex items-center gap-2 px-5 py-3 bg-moss-600 text-white rounded-xl font-medium hover:bg-moss-800 transition-colors"
        >
          <CheckCircle2 className="w-4 h-4" /> Mark All Watered
        </button>
        <button
          onClick={() => api.skipToday().then(() => window.location.reload())}
          className="flex items-center gap-2 px-5 py-3 bg-soil-100 text-soil-600 rounded-xl font-medium hover:bg-soil-200 transition-colors"
        >
          <SkipForward className="w-4 h-4" /> Skip Today
        </button>
      </div>

      {/* Recent Activity */}
      <div className="bg-white rounded-2xl p-6 shadow-sm border border-moss-100">
        <h3 className="font-display text-lg mb-4">Recent Activity</h3>
        {recentLogs.length === 0 ? (
          <p className="text-moss-400 text-sm">No activity yet. Add some plants to get started.</p>
        ) : (
          <div className="space-y-3">
            {recentLogs.map((log) => (
              <div key={log.id} className="flex items-center justify-between py-2 border-b border-moss-50 last:border-0">
                <div className="flex items-center gap-3">
                  <span className={`w-2 h-2 rounded-full ${
                    log.type === 'manual' ? 'bg-moss-400' :
                    log.type === 'rain' ? 'bg-rain-400' :
                    log.type === 'skipped' ? 'bg-soil-400' : 'bg-yellow-400'
                  }`} />
                  <span className="text-sm">
                    Plant #{log.plant_id} — <span className="capitalize font-medium">{log.type}</span>
                  </span>
                </div>
                <span className="text-xs text-moss-400">
                  {new Date(log.timestamp).toLocaleString('nl-NL')}
                </span>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
