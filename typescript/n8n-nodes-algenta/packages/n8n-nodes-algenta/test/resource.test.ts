import { describe, expect, it } from 'vitest';

import { Algenta } from '../nodes/Algenta/Algenta.node';
import {
	EXECUTE_DECISION,
	GET_CONTRACT,
	LOG_DECISION,
	PLAN_DECISION,
	QUERY_DATA,
	RECOMMEND,
	SIMULATE,
} from '../src/contract';

describe('resource declaration', () => {
	it('groups every operation under an explicit resource without changing defaults', () => {
		const properties = new Algenta().description.properties;
		const resource = properties.find((property) => property.name === 'resource');
		const operation = properties.find((property) => property.name === 'operation');

		expect(resource).toBeDefined();
		expect(resource?.default).toBe('contract');
		expect(resource?.options?.map((option) => option.value)).toEqual(['contract', 'data', 'decision']);
		expect(operation?.default).toBe(GET_CONTRACT);
		expect(operation?.options).toHaveLength(7);

		const expectedResource: Record<string, string> = {
			[GET_CONTRACT]: 'contract',
			[QUERY_DATA]: 'data',
			[SIMULATE]: 'decision',
			[RECOMMEND]: 'decision',
			[PLAN_DECISION]: 'decision',
			[LOG_DECISION]: 'decision',
			[EXECUTE_DECISION]: 'decision',
		};
		for (const option of operation?.options ?? []) {
			expect(option.displayOptions?.show?.resource).toEqual([expectedResource[String(option.value)]]);
		}
	});
});
