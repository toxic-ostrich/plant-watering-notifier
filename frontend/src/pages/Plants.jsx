import React, { useEffect, useState, useCallback } from 'react';
import { Plus, Pencil, Trash2, Droplets, Search, Leaf, MapPin, X } from 'lucide-react';
import { api } from '../api';

function Modal({ open, onClose, title, children }) {
  if (!open) return null;
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40" onClick={onClose}>
      <div className="bg-white rounded-2xl shadow-xl w-full max-w-lg mx-4 max-h-[85vh] overflow-y-auto" onClick={(e) => e.stopPropagation()}>
        <div className="flex items-center justify-between p-5 border-b border-moss-100">
          <h3 className="font-display text-xl">{title}</h3>
          <button onClick={onClose} className="text-moss-400 hover:text-moss-600"><X className="w-5 h-5" /></button>
        </div>
        <div className="p-5">{children}</div>
      </div>
    </div>
  );
}

function Input({ label, ...props }) {
  return (
    <label className="block mb-4">
      <span className="text-sm font-medium text-moss-600 mb-1 block">{label}</span>
      <input className="w-full px-4 py-2.5 rounded-xl border border-moss-200 bg-moss-50 text-sm focus:outline-none focus:ring-2 focus:ring-moss-400" {...props} />
    </label>
  );
}

function Select({ label, children, ...props }) {
  return (
    <label className="block mb-4">
      <span className="text-sm font-medium text-moss-600 mb-1 block">{label}</span>
      <select className="w-full px-4 py-2.5 rounded-xl border border-moss-200 bg-moss-50 text-sm focus:outline-none focus:ring-2 focus:ring-moss-400" {...props}>
        {children}
      </select>
    </label>
  );
}

export default function Plants() {
  const [plants, setPlants] = useState([]);
  const [zones, setZones] = useState([]);
  const [loading, setLoading] = useState(true);
  const [plantModal, setPlantModal] = useState(null); // null | 'new' | plant object
  const [zoneModal, setZoneModal] = useState(null);
  const [careModal, setCareModal] = useState(null); // plant object for manual care
  const [form, setForm] = useState({});
  const [zoneForm, setZoneForm] = useState({});
  const [careForm, setCareForm] = useState({ min_watering_days: 2, max_watering_days: 7, sunlight: '' });
  const [speciesResults, setSpeciesResults] = useState([]);
  const [searchTimeout, setSearchTimeout] = useState(null);

  const load = useCallback(async () => {
    try {
      const [p, z] = await Promise.all([api.getPlants(), api.getZones()]);
      setPlants(p);
      setZones(z);
    } catch (e) { console.error(e); }
    finally { setLoading(false); }
  }, []);

  useEffect(() => { load(); }, [load]);

  // Species search with debounce
  const handleSpeciesSearch = (val) => {
    setForm((f) => ({ ...f, species: val }));
    if (searchTimeout) clearTimeout(searchTimeout);
    if (val.length >= 2) {
      setSearchTimeout(setTimeout(async () => {
        try {
          const results = await api.searchSpecies(val);
          setSpeciesResults(results);
        } catch { setSpeciesResults([]); }
      }, 400));
    } else {
      setSpeciesResults([]);
    }
  };

  const savePlant = async () => {
    try {
      if (plantModal === 'new') {
        await api.createPlant(form);
      } else {
        await api.updatePlant(plantModal.id, form);
      }
      setPlantModal(null);
      setForm({});
      await load();
    } catch (e) { alert(e.message); }
  };

  const deletePlant = async (id) => {
    if (!confirm('Delete this plant?')) return;
    await api.deletePlant(id);
    await load();
  };

  const waterPlant = async (id) => {
    await api.waterPlant(id);
    await load();
  };

  const saveZone = async () => {
    try {
      if (zoneModal === 'new') {
        await api.createZone(zoneForm);
      } else {
        await api.updateZone(zoneModal.id, zoneForm);
      }
      setZoneModal(null);
      setZoneForm({});
      await load();
    } catch (e) { alert(e.message); }
  };

  const deleteZone = async (id) => {
    if (!confirm('Delete this zone? Plants in this zone will become unassigned.')) return;
    await api.deleteZone(id);
    await load();
  };

  const checkCare = async (plant) => {
    const care = await api.getPlantCare(plant.id);
    if (!care) {
      setCareModal(plant);
      setCareForm({ species: plant.species, min_watering_days: 2, max_watering_days: 7, sunlight: '' });
    } else {
      alert(`Care data (${care.source}): water every ${care.min_watering_days}–${care.max_watering_days} days`);
    }
  };

  const saveManualCare = async () => {
    try {
      await api.setManualCare(careModal.id, careForm);
      setCareModal(null);
      alert('Manual care data saved.');
    } catch (e) { alert(e.message); }
  };

  if (loading) return <div className="text-center py-16 text-moss-400">Loading...</div>;

  return (
    <div className="space-y-8">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="font-display text-3xl mb-1">Plants & Zones</h2>
          <p className="text-moss-400">Manage your garden inventory</p>
        </div>
        <div className="flex gap-2">
          <button onClick={() => { setZoneModal('new'); setZoneForm({ name: '', sun_exposure: 'full_sun', soil_type: '', rain_coverage: 1, watering_threshold_mm: '', notes: '' }); }}
            className="flex items-center gap-2 px-4 py-2.5 bg-soil-100 text-soil-600 rounded-xl text-sm font-medium hover:bg-soil-200">
            <MapPin className="w-4 h-4" /> Add Zone
          </button>
          <button onClick={() => { setPlantModal('new'); setForm({ name: '', species: '', zone_id: '', date_planted: '' }); }}
            className="flex items-center gap-2 px-4 py-2.5 bg-moss-600 text-white rounded-xl text-sm font-medium hover:bg-moss-800">
            <Plus className="w-4 h-4" /> Add Plant
          </button>
        </div>
      </div>

      {/* Zones */}
      {zones.length > 0 && (
        <div>
          <h3 className="font-display text-lg mb-3">Zones</h3>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
            {zones.map((z) => (
              <div key={z.id} className="bg-white rounded-xl p-4 border border-moss-100 shadow-sm">
                <div className="flex items-center justify-between mb-2">
                  <span className="font-semibold text-sm">{z.name}</span>
                  <div className="flex gap-1">
                    <button onClick={() => { setZoneModal(z); setZoneForm(z); }} className="text-moss-400 hover:text-moss-600"><Pencil className="w-3.5 h-3.5" /></button>
                    <button onClick={() => deleteZone(z.id)} className="text-red-400 hover:text-red-600"><Trash2 className="w-3.5 h-3.5" /></button>
                  </div>
                </div>
                <div className="text-xs text-moss-400 space-y-0.5">
                  <p>Sun: {z.sun_exposure.replace('_', ' ')} · Soil: {z.soil_type || '—'}</p>
                  <p>Rain coverage: {(z.rain_coverage * 100).toFixed(0)}% · Threshold: {z.watering_threshold_mm ?? 'default'} mm</p>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Plants */}
      <div>
        <h3 className="font-display text-lg mb-3">Plants ({plants.length})</h3>
        {plants.length === 0 ? (
          <div className="bg-white rounded-2xl p-12 text-center border border-moss-100">
            <Leaf className="w-10 h-10 text-moss-200 mx-auto mb-3" />
            <p className="text-moss-400">No plants yet. Add your first plant above.</p>
          </div>
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
            {plants.map((p) => (
              <div key={p.id} className="bg-white rounded-2xl p-5 border border-moss-100 shadow-sm group">
                <div className="flex items-start justify-between mb-3">
                  <div>
                    <h4 className="font-semibold">{p.name}</h4>
                    <p className="text-xs text-moss-400 italic">{p.species}</p>
                  </div>
                  <div className="flex gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
                    <button onClick={() => { setPlantModal(p); setForm({ name: p.name, species: p.species, zone_id: p.zone_id || '', date_planted: p.date_planted?.split('T')[0] || '' }); }}
                      className="text-moss-400 hover:text-moss-600"><Pencil className="w-4 h-4" /></button>
                    <button onClick={() => deletePlant(p.id)} className="text-red-400 hover:text-red-600"><Trash2 className="w-4 h-4" /></button>
                  </div>
                </div>
                {p.zone && (
                  <span className="inline-flex items-center gap-1 px-2 py-0.5 bg-soil-50 text-soil-600 text-xs rounded-full mb-3">
                    <MapPin className="w-3 h-3" /> {p.zone.name}
                  </span>
                )}
                <div className="flex gap-2 mt-2">
                  <button onClick={() => waterPlant(p.id)}
                    className="flex items-center gap-1 px-3 py-1.5 bg-rain-50 text-rain-600 rounded-lg text-xs font-medium hover:bg-rain-100">
                    <Droplets className="w-3 h-3" /> Water
                  </button>
                  <button onClick={() => checkCare(p)}
                    className="flex items-center gap-1 px-3 py-1.5 bg-moss-50 text-moss-600 rounded-lg text-xs font-medium hover:bg-moss-100">
                    <Search className="w-3 h-3" /> Care Info
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Plant Modal */}
      <Modal open={!!plantModal} onClose={() => setPlantModal(null)} title={plantModal === 'new' ? 'Add Plant' : 'Edit Plant'}>
        <Input label="Name" value={form.name || ''} onChange={(e) => setForm((f) => ({ ...f, name: e.target.value }))} placeholder="e.g. Cherry Tomatoes" />
        <div className="relative">
          <Input label="Species" value={form.species || ''} onChange={(e) => handleSpeciesSearch(e.target.value)} placeholder="Search species..." />
          {speciesResults.length > 0 && (
            <div className="absolute z-10 mt-[-12px] w-full bg-white border border-moss-200 rounded-xl shadow-lg max-h-40 overflow-y-auto">
              {speciesResults.map((s, i) => (
                <button key={i} onClick={() => { setForm((f) => ({ ...f, species: s.alias || s.pid })); setSpeciesResults([]); }}
                  className="w-full text-left px-4 py-2 text-sm hover:bg-moss-50">
                  {s.alias || s.pid}
                </button>
              ))}
            </div>
          )}
        </div>
        <Select label="Zone" value={form.zone_id || ''} onChange={(e) => setForm((f) => ({ ...f, zone_id: e.target.value ? parseInt(e.target.value) : null }))}>
          <option value="">No zone</option>
          {zones.map((z) => <option key={z.id} value={z.id}>{z.name}</option>)}
        </Select>
        <Input label="Date Planted" type="date" value={form.date_planted || ''} onChange={(e) => setForm((f) => ({ ...f, date_planted: e.target.value }))} />
        <button onClick={savePlant} className="w-full py-3 bg-moss-600 text-white rounded-xl font-medium hover:bg-moss-800 transition-colors">
          {plantModal === 'new' ? 'Add Plant' : 'Save Changes'}
        </button>
      </Modal>

      {/* Zone Modal */}
      <Modal open={!!zoneModal} onClose={() => setZoneModal(null)} title={zoneModal === 'new' ? 'Add Zone' : 'Edit Zone'}>
        <Input label="Name" value={zoneForm.name || ''} onChange={(e) => setZoneForm((f) => ({ ...f, name: e.target.value }))} placeholder="e.g. Greenhouse" />
        <Select label="Sun Exposure" value={zoneForm.sun_exposure || 'full_sun'} onChange={(e) => setZoneForm((f) => ({ ...f, sun_exposure: e.target.value }))}>
          <option value="full_sun">Full Sun</option>
          <option value="partial">Partial</option>
          <option value="shade">Shade</option>
        </Select>
        <Input label="Soil Type" value={zoneForm.soil_type || ''} onChange={(e) => setZoneForm((f) => ({ ...f, soil_type: e.target.value }))} placeholder="e.g. Clay, Sandy" />
        <label className="block mb-4">
          <span className="text-sm font-medium text-moss-600 mb-1 block">Rain Coverage: {((zoneForm.rain_coverage ?? 1) * 100).toFixed(0)}%</span>
          <input type="range" min="0" max="1" step="0.05" value={zoneForm.rain_coverage ?? 1}
            onChange={(e) => setZoneForm((f) => ({ ...f, rain_coverage: parseFloat(e.target.value) }))}
            className="w-full accent-moss-600" />
          <div className="flex justify-between text-xs text-moss-400"><span>Fully sheltered</span><span>Fully exposed</span></div>
        </label>
        <Input label="Watering Threshold (mm) — leave blank for global default" type="number" step="0.5"
          value={zoneForm.watering_threshold_mm ?? ''} onChange={(e) => setZoneForm((f) => ({ ...f, watering_threshold_mm: e.target.value ? parseFloat(e.target.value) : null }))} />
        <Input label="Notes" value={zoneForm.notes || ''} onChange={(e) => setZoneForm((f) => ({ ...f, notes: e.target.value }))} />
        <button onClick={saveZone} className="w-full py-3 bg-moss-600 text-white rounded-xl font-medium hover:bg-moss-800 transition-colors">
          {zoneModal === 'new' ? 'Add Zone' : 'Save Changes'}
        </button>
      </Modal>

      {/* Manual Care Modal */}
      <Modal open={!!careModal} onClose={() => setCareModal(null)} title="Manual Care Data">
        <p className="text-sm text-moss-400 mb-4">
          Species <strong>{careModal?.species}</strong> was not found in OpenPlantBook. Enter care data manually:
        </p>
        <Input label="Min Watering Interval (days)" type="number" value={careForm.min_watering_days}
          onChange={(e) => setCareForm((f) => ({ ...f, min_watering_days: parseInt(e.target.value) }))} />
        <Input label="Max Watering Interval (days)" type="number" value={careForm.max_watering_days}
          onChange={(e) => setCareForm((f) => ({ ...f, max_watering_days: parseInt(e.target.value) }))} />
        <Input label="Sunlight Needs" value={careForm.sunlight}
          onChange={(e) => setCareForm((f) => ({ ...f, sunlight: e.target.value }))} placeholder="e.g. Full sun, Partial shade" />
        <button onClick={saveManualCare} className="w-full py-3 bg-moss-600 text-white rounded-xl font-medium hover:bg-moss-800 transition-colors">
          Save Care Data
        </button>
      </Modal>
    </div>
  );
}
