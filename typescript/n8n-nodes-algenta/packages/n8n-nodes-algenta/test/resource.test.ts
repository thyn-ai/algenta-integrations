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
		const operations = properties.filter((property) => property.name === 'operation');

		expect(resource).toBeDefined();
		expect(resource?.default).toBe('capability');
		expect(resource?.options?.map((option) => option.value)).toEqual(['capability', 'dataset', 'workflow']);
		expect(operations).toHaveLength(3);

		const expected = [
			{ resource: 'capability', defaultOperation: GET_CONTRACT, options: [GET_CONTRACT] },
			{ resource: 'dataset', defaultOperation: QUERY_DATA, options: [QUERY_DATA] },
			{
				resource: 'workflow',
				defaultOperation: SIMULATE,
				options: [SIMULATE, RECOMMEND, PLAN_DECISION, LOG_DECISION, EXECUTE_DECISION],
			},
		];
		for (const [index, operation] of operations.entries()) {
			const expectation = expected[index];
			expect(operation.default).toBe(expectation.defaultOperation);
			expect(operation.displayOptions?.show?.resource).toEqual([expectation.resource]);
			expect(operation.options?.map((option) => option.value)).toEqual(expectation.options);
			for (const option of operation.options ?? []) {
				expect(option.displayOptions).toBeUndefined();
			}
		}
	});
});
