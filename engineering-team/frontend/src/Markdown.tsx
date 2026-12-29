import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

// Renders a Crew reply as GitHub-flavoured markdown. Raw HTML is not rendered (react-markdown
// escapes it by default), and links open in a new tab. Partial markdown while streaming is fine:
// the parser always produces a tree, an unclosed table or code fence just renders as far as it goes.
export default function Markdown({ text }: { text: string }) {
  return (
    <div className="markdown">
      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        skipHtml
        components={{ a: ({ node: _node, ...p }) => <a {...p} target="_blank" rel="noopener noreferrer" /> }}
      >
        {text}
      </ReactMarkdown>
    </div>
  );
}
