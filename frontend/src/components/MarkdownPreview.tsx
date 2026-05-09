import Markdown from "react-markdown";
import rehypeHighlight from "rehype-highlight";

interface MarkdownPreviewProps {
  content: string;
}

export default function MarkdownPreview({ content }: MarkdownPreviewProps) {
  return (
    <div style={{ maxHeight: 500, overflow: "auto", padding: 16, background: "#fafafa", borderRadius: 8 }}>
      <Markdown rehypePlugins={[rehypeHighlight]}>{content}</Markdown>
    </div>
  );
}
