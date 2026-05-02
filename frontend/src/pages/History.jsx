import React, { useEffect, useState } from 'react';
import { Droplets } from 'lucide-react';
import { BarChart, Bar, LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer, ComposedChart, Area } from 'recharts';
import { api } from '../api';

export default function History() {
  const [logs, setLogs] = useState([]);
  const [weather, setWeather] = useState(null);
  const [plants, setPlants] = useState([]);
  const [days, setDays] = useState(14);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    Promise.all([
      api.getWateringLog(days),
      api.getWeatherHistory(days * 24),
      api.getPlants(),
    ])
      .then(([l, w, p]) => { setLogs(l); setWeather(w); setPlants(p); })
      .catch(console.error)
      .finally(() => setLoading(false));
  }, [days]);

  const plantMap = Object.fromEntries(plants.map((p) => [p.id, p.name]));

  // Aggregate logs by day
  const logsByDay = {};
  logs.forEach((l) => {
    const day = new Date(l.timestamp).toLocaleDateString('nl-NL', { day: '2-digit', month: 'short' });
    if (!logsByDay[day]) logsByDay[day] = { day, watered: 0, skipped: 0, reminders: 0, rain: 0 };
    if (l.type === 'manual') logsByDay[day].watered++;
    if (l.type === 'skipped') logsByDay[day].skipped++;
    if (l.type === 'reminder') logsByDay[day].reminders++;
  });

  // Add rainfall data by day
  (weather?.entries || []).forEach((e) => {
    const day = new Date(e.timestamp).toLocaleDateString('nl-NL', { day: '2-digit', month: 'short' });
    if (!logsByDay[day]) logsByDay[day] = { day, watered: 0, skipped: 0, reminders: 0, rain: 0 };
    logsByDay[day].rain += e.rainfall_mm;
  });

  const chartData = Object.values(logsByDay).reverse();

  const typeColors = {
    manual: 'bg-moss-400',
    rain: 'bg-rain-400',
    reminder: 'bg-yellow-400',
    skipped: 'bg-soil-400',
  };

  if (loading) return <div className="text-center py-16 text-moss-400">Loading...</div>;

  return (
    <div className="space-y-8">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="font-display text-3xl mb-1">History</h2>
          <p className="text-moss-400">Watering activity & rainfall over time</p>
        </div>
        <select
          value={days}
          onChange={(e) => setDays(parseInt(e.target.value))}
          className="px-4 py-2 rounded-xl border border-moss-200 bg-white text-sm"
        >
          <option value={7}>7 days</option>
          <option value={14}>14 days</option>
          <option value={30}>30 days</option>
          <option value={60}>60 days</option>
        </select>
      </div>

      {/* Combined Chart */}
      {chartData.length > 0 && (
        <div className="bg-white rounded-2xl p-6 shadow-sm border border-moss-100">
          <h3 className="font-display text-lg mb-4">Watering vs Rainfall</h3>
          <ResponsiveContainer width="100%" height={250}>
            <ComposedChart data={chartData}>
              <XAxis dataKey="day" tick={{ fontSize: 11 }} />
              <YAxis yAxisId="left" tick={{ fontSize: 11 }} label={{ value: 'Count', angle: -90, position: 'insideLeft', style: { fontSize: 11 } }} />
              <YAxis yAxisId="right" orientation="right" tick={{ fontSize: 11 }} label={{ value: 'mm', angle: 90, position: 'insideRight', style: { fontSize: 11 } }} />
              <Tooltip />
              <Bar yAxisId="left" dataKey="watered" fill="#6fa06f" name="Watered" radius={[4, 4, 0, 0]} />
              <Bar yAxisId="left" dataKey="skipped" fill="#b8945a" name="Skipped" radius={[4, 4, 0, 0]} />
              <Area yAxisId="right" dataKey="rain" fill="#adcbeb" stroke="#5a94cc" name="Rain (mm)" fillOpacity={0.3} />
            </ComposedChart>
          </ResponsiveContainer>
        </div>
      )}

      {/* Log List */}
      <div className="bg-white rounded-2xl p-6 shadow-sm border border-moss-100">
        <h3 className="font-display text-lg mb-4">Activity Log</h3>
        {logs.length === 0 ? (
          <p className="text-moss-400 text-sm">No log entries for this period.</p>
        ) : (
          <div className="space-y-2 max-h-[500px] overflow-y-auto">
            {logs.map((log) => (
              <div key={log.id} className="flex items-center justify-between py-2 px-3 rounded-lg hover:bg-moss-50">
                <div className="flex items-center gap-3">
                  <span className={`w-2.5 h-2.5 rounded-full ${typeColors[log.type] || 'bg-gray-300'}`} />
                  <span className="text-sm">
                    <strong>{plantMap[log.plant_id] || `Plant #${log.plant_id}`}</strong>
                    {' — '}
                    <span className="capitalize text-moss-400">{log.type}</span>
                    {log.amount_mm != null && <span className="text-moss-400"> ({log.amount_mm} mm)</span>}
                  </span>
                </div>
                <span className="text-xs text-moss-400 whitespace-nowrap">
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
