import { execFileSync } from 'node:child_process';
import { expect, it } from 'vitest';

it('checks the browser-monitor result and configuration rules', () => {
  const output = execFileSync('python3', ['-m', 'unittest', 'discover', '-s', 'scripts/tests'], { encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'] });
  expect(output).toContain('резултатът е записан в базата');
});
