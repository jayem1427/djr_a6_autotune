// Opening a simulator from anywhere: scan its fake bus and connect with the
// setup saved for that simulator (never the real machine's, issue #22).
import { api } from './api';
import { live } from './live.svelte';
import { AXIS_NAMES, blankAxis, scanCache } from './draft.svelte';
import type { MachineSetup } from './types';

export async function openSim(name: string): Promise<void> {
  const found = await api.scan(name);
  scanCache.iface = name;
  scanCache.slaves = found;
  const drives = found.filter((s) => s.profile_id);
  const base: MachineSetup = await api.getSetup(name);
  base.interface = name;
  const have = new Set(drives.map((d) => d.position));
  base.axes = base.axes.filter((a) => have.has(a.slave));
  if (!base.axes.length) base.axes = drives.map((d, i) => blankAxis(AXIS_NAMES[i] ?? `J${i}`, d.position));
  await api.connect(base);
  await live.loadSetup();
}

/** Leave the simulator: the bus closes and the start page shows again. */
export async function exitSim(): Promise<void> {
  await api.disconnect();
  scanCache.slaves = null;
}
