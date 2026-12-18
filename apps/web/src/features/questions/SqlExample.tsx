/** A question's SQL example: the statements and what they give. SQL does not run in the browser. */
import { CodeBlock } from './CodeBlock.tsx';
import { type SqlExampleContent, sqlValue } from './content.ts';

function Part({ title, code }: { readonly title: string; readonly code: string }) {
  return (
    <div className="flex flex-col gap-1">
      <h4 className="text-sm font-semibold text-graphite">{title}</h4>
      <CodeBlock label={title} code={code} />
    </div>
  );
}

export function SqlExample({ example }: { readonly example: SqlExampleContent }) {
  return (
    <section aria-labelledby="example-heading" className="flex flex-col gap-3">
      <h3 id="example-heading" className="text-lg">
        See it in SQL
      </h3>
      {example.setup !== '' && <Part title="Set up" code={example.setup} />}
      {example.transaction.length > 0 && (
        <Part
          title="Run together, in one transaction"
          code={example.transaction.map((line) => `${line};`).join('\n')}
        />
      )}
      <Part title="Query" code={example.query} />
      {example.params.length > 0 && (
        <p>
          The <code>?</code> stands for: <code>{example.params.map(sqlValue).join(', ')}</code>
        </p>
      )}
      {example.rows !== null && (
        <Part
          title="Rows it returns"
          code={
            example.rows.length === 0
              ? '(no rows)'
              : example.rows.map((row) => row.map(sqlValue).join(' | ')).join('\n')
          }
        />
      )}
      {example.contains !== null && (
        <p>
          The result mentions <code>{example.contains}</code>.
        </p>
      )}
      {example.note !== null && <p>{example.note}</p>}
    </section>
  );
}
