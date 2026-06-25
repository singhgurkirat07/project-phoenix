import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { CodeBlock } from './CodeBlock'

interface MarkdownRendererProps {
  content: string
  isStreaming?: boolean
}

export function MarkdownRenderer({ content, isStreaming }: MarkdownRendererProps) {
  return (
    <div className={`markdown-body text-sm text-phoenix-text ${isStreaming ? 'cursor-blink' : ''}`}>
      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        components={{
          code({ node, className, children, ...props }) {
            const match = /language-(\w+)/.exec(className || '')
            const codeStr = String(children).replace(/\n$/, '')
            const isBlock = codeStr.includes('\n') || match

            if (isBlock) {
              return (
                <CodeBlock language={match?.[1] || ''}>
                  {codeStr}
                </CodeBlock>
              )
            }
            return (
              <code className={className} {...props}>
                {children}
              </code>
            )
          },
          // Open links in new tab
          a({ href, children }) {
            return (
              <a href={href} target="_blank" rel="noopener noreferrer">
                {children}
              </a>
            )
          },
          // Prevent wrapping p tags inside list items from adding extra margin
          p({ children }) {
            return <p>{children}</p>
          },
        }}
      >
        {content}
      </ReactMarkdown>
    </div>
  )
}
