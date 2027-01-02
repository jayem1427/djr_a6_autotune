// Opening a simulator from anywhere: scan its fake bus and connect with the
// setup saved for that simulator (never the real machine's, issue #22).
import { api } from './api';
import { live } from './live.svelte';
import { AXIS_NAMES, blankAxis, scanCache } from './draft.svelte';
import type { MachineSetup } from './types';

export async function openSim(name: string): Promise<void> {
  const base: MachineSetup = await api.getSetup(name);
  // The I/O simulator (issue #31): its drives answer only with output 0 of
  // module 1 on. A first visit has no saved drive power output yet.
  const power = /[?&]power=1/.test(name) && !base.power_outputs?.length ? [{ position: 1, bit: 0, label: 'drive power' }] : undefined;
  const found = await api.scan(name, power);
  scanCache.iface = name;
  scanCache.slaves = found;
  const drives = found.filter((s) => s.profile_id);
  base.interface = name;
  if (power) base.power_outputs = power;
  const have = new Set(drives.map((d) => d.position));
  base.axes = base.axes.filter((a) => have.has(a.slave));
  if (!base.axes.length) base.axes = drives.map((d, i) => blankAxis(AXIS_NAMES[i] ?? `J${i}`, d.position));
  // A simulator's bus is whatever its name says: a new layout is expected.
  await api.connect({ ...base, accept_bus_layout: true } as MachineSetup);
  await live.loadSetup();
}

/** Leave the simulator: the bus closes and the start page shows again. */
export async function exitSim(): Promise<void> {
  await api.disconnect();
  scanCache.slaves = null;
}
