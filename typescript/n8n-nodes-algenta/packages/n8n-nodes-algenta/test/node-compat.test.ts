import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { resolve } from 'node:path';

import { describe, expect, it } from 'vitest';

const packageRoot = resolve(__dirname, '..');

describe('Node compatibility', () => {
	it('declares the runtime required by the resolved expression sandbox', () => {
		const workspace = JSON.parse(readFileSync(resolve(packageRoot, '../../package.json'), 'utf8'));
		const published = JSON.parse(readFileSync(resolve(packageRoot, 'package.json'), 'utf8'));
		const ci = readFileSync(resolve(packageRoot, '../../../../.github/workflows/ci.yml'), 'utf8');

		expect(workspace.engines.node).toBe('>=24.0.0');
		expect(published.engines.node).toBe('>=24.0.0');
		expect(workspace.pnpm.neverBuiltDependencies ?? []).not.toContain('isolated-vm');
		expect(ci).toContain('node-version: "24"');
	});

	it('evaluates JavaScript in the native expression sandbox', () => {
		const packageRequire = createRequire(resolve(packageRoot, 'package.json'));
		const workflowRequire = createRequire(packageRequire.resolve('n8n-workflow'));
		const runtimeRequire = createRequire(workflowRequire.resolve('@n8n/expression-runtime'));
		const { Isolate } = runtimeRequire('isolated-vm') as {
			Isolate: new () => {
				createContextSync(): { evalSync(source: string, options: { timeout: number }): unknown };
				dispose(): void;
			};
		};
		const isolate = new Isolate();
		try {
			const context = isolate.createContextSync();
			expect(context.evalSync('2 + 2', { timeout: 1000 })).toBe(4);
		} finally {
			isolate.dispose();
		}
	});
});
