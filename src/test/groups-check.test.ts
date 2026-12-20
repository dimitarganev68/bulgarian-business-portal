import { execFileSync } from 'node:child_process';
import { expect, it } from 'vitest';

it('checks the browser-monitor result and configuration rules', () => {
  const output = execFileSync('python3', ['-m', 'unittest', 'discover', '-s', 'scripts/tests'], { encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'] });
  expect(output).toContain('резултатът е записан в базата');
});

it('checks rendered Groups and rejects authentication and data failures', () => {
  const output = execFileSync('python3', ['scripts/tests/browser_groups_check.py'], { encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'] });
  expect(output).toContain('empty_success: OK');
  expect(output).toContain('groups_failure: OK');
  expect(output).toContain('login_failure: OK');
}, 60000);
