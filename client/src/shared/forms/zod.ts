import type { FormInstance } from 'antd';
import type { NamePath } from 'antd/es/form/interface';
import type { ZodType } from 'zod';

function toNamePath(path: PropertyKey[]): NamePath {
  return path.map((segment) => (typeof segment === 'symbol' ? segment.description ?? '' : segment));
}

/**
 * Validate a complete Ant Form value object with Zod and attach every issue to
 * the corresponding Ant field. Ant Form remains the only form state owner.
 */
export function parseZodForm<T>(
  form: FormInstance<T>,
  schema: ZodType<T>,
  values: unknown,
): T | undefined {
  const result = schema.safeParse(values);
  if (result.success) return result.data;

  const fields = result.error.issues.map((issue) => ({
      name: toNamePath(issue.path),
      errors: [issue.message],
    }));
  form.setFields(fields as Parameters<typeof form.setFields>[0]);
  const firstIssue = result.error.issues[0];
  if (firstIssue) form.scrollToField(toNamePath(firstIssue.path), { focus: true });
  return undefined;
}

export interface ProblemDetails {
  type?: string;
  title?: string;
  status?: number;
  detail?: string;
  code?: string;
  field_errors?: Record<string, string[] | string>;
  request_id?: string;
  retryable?: boolean;
}

/** Map API problem field errors such as `items.0.quantity` to nested Ant fields. */
export function applyProblemFields<T>(form: FormInstance<T>, problem: ProblemDetails): void {
  const entries = Object.entries(problem.field_errors ?? {});
  if (!entries.length) return;

  const fields = entries.map(([path, errors]) => ({
      name: path.split('.').map((part) => (/^\d+$/.test(part) ? Number(part) : part)),
      errors: Array.isArray(errors) ? errors : [errors],
    }));
  form.setFields(fields as Parameters<typeof form.setFields>[0]);
  form.scrollToField(entries[0][0].split('.'), { focus: true });
}
