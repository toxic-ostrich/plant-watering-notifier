import React, { useEffect, useState } from 'react';
import { Save, Check } from 'lucide-react';
import { api } from '../api';

const FIELDS = [
  { key: 'garden_lat', label: 'Garden Latitude', type: 'number', step: '0.0001', placeholder: '52.3676' },
  { key: 'garden_lon', label: 'Garden Longitude', type: 'number', step: '0.0001', placeholder: '4.9041' },
  { key: 'ntfy_topic', label: 'Ntfy Topic', type: 'text', placeholder: 'plant-watering-notifier' },
  { key: 'ntfy_server', label: 'Ntfy Server URL', type: 'text', placeholder: 'https://ntfy.sh' },
  { key: 'default_threshold_mm', label: 'Default Rain Threshold (mm)', type: 'number', step: '0.5', placeholder: '5.0' },
  { key: 'notification_hour', label: 'Notification Hour (24h)', type: 'number', min: 0, max: 23, placeholder: '16' },
  { key: 'catchup_hour', label: 'Catchup Hour (24h)', type: 'number', min: 0, max: 23, placeholder: '8' },
];

export default function Settings() {
  const [values, setValues] = useState({});
  const [saved, setSaved] = useState({});
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.getSettings()
      .then((settings) => {
        const map = {};
        settings.forEach((s) => { map[s.key] = s.value; });
        setValues(map);
      })
      .catch(console.error)
      .finally(() => setLoading(false));
  }, []);

  const save = async (key) => {
    try {
      await api.updateSetting(key, values[key] || '');
      setSaved((s) => ({ ...s, [key]: true }));
      setTimeout(() => setSaved((s) => ({ ...s, [key]: false })), 2000);
    } catch (e) { alert(e.message); }
  };

  if (loading) return <div className="text-center py-16 text-moss-400">Loading...</div>;

  return (
    <div className="space-y-8">
      <div>
        <h2 className="font-display text-3xl mb-1">Settings</h2>
        <p className="text-moss-400">Configure location, notifications, and thresholds</p>
      </div>

      <div className="bg-white rounded-2xl p-6 shadow-sm border border-moss-100 space-y-6">
        {FIELDS.map((f) => (
          <div key={f.key} className="flex items-end gap-3">
            <label className="flex-1">
              <span className="text-sm font-medium text-moss-600 mb-1 block">{f.label}</span>
              <input
                type={f.type}
                step={f.step}
                min={f.min}
                max={f.max}
                placeholder={f.placeholder}
                value={values[f.key] || ''}
                onChange={(e) => setValues((v) => ({ ...v, [f.key]: e.target.value }))}
                className="w-full px-4 py-2.5 rounded-xl border border-moss-200 bg-moss-50 text-sm focus:outline-none focus:ring-2 focus:ring-moss-400"
              />
            </label>
            <button
              onClick={() => save(f.key)}
              className={`px-4 py-2.5 rounded-xl text-sm font-medium transition-colors flex items-center gap-2
                ${saved[f.key] ? 'bg-moss-100 text-moss-600' : 'bg-moss-600 text-white hover:bg-moss-800'}`}
            >
              {saved[f.key] ? <><Check className="w-4 h-4" /> Saved</> : <><Save className="w-4 h-4" /> Save</>}
            </button>
          </div>
        ))}
      </div>

      <div className="bg-white rounded-2xl p-6 shadow-sm border border-moss-100">
        <h3 className="font-display text-lg mb-3">Ntfy Setup</h3>
        <div className="text-sm text-moss-400 space-y-2">
          <p>1. Install the <strong>ntfy</strong> app on your phone (Android: Play Store, iOS: App Store).</p>
          <p>2. Subscribe to your topic: <code className="bg-moss-50 px-2 py-0.5 rounded text-moss-600">{values.ntfy_topic || 'plant-watering-notifier'}</code></p>
          <p>3. Notifications will arrive daily at {values.notification_hour || '16'}:00 when plants need watering.</p>
        </div>
      </div>
    </div>
  );
}
