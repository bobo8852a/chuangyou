import { useMemo } from "react";
import { Space, Tag, Typography } from "antd";

const { Text } = Typography;

interface DiffViewerProps {
  oldText: string;
  newText: string;
  title?: string;
}

interface DiffSegment {
  type: "added" | "removed" | "unchanged";
  content: string;
}

function computeDiff(oldLines: string[], newLines: string[]): DiffSegment[][] {
  const result: DiffSegment[][] = [];
  const oldSet = new Set(oldLines);
  const newSet = new Set(newLines);

  let oldIdx = 0;
  let newIdx = 0;

  while (oldIdx < oldLines.length || newIdx < newLines.length) {
    const oldLine = oldLines[oldIdx];
    const newLine = newLines[newIdx];

    if (oldIdx >= oldLines.length) {
      result.push([{ type: "added", content: newLine }]);
      newIdx++;
    } else if (newIdx >= newLines.length) {
      result.push([{ type: "removed", content: oldLine }]);
      oldIdx++;
    } else if (oldLine === newLine) {
      result.push([{ type: "unchanged", content: oldLine }]);
      oldIdx++;
      newIdx++;
    } else if (!newSet.has(oldLine)) {
      result.push([{ type: "removed", content: oldLine }]);
      oldIdx++;
    } else if (!oldSet.has(newLine)) {
      result.push([{ type: "added", content: newLine }]);
      newIdx++;
    } else {
      result.push([{ type: "removed", content: oldLine }]);
      result.push([{ type: "added", content: newLine }]);
      oldIdx++;
      newIdx++;
    }
  }

  return result;
}

export default function DiffViewer({ oldText, newText, title }: DiffViewerProps) {
  const diffResult = useMemo(() => {
    const oldLines = oldText.split("\n");
    const newLines = newText.split("\n");
    return computeDiff(oldLines, newLines);
  }, [oldText, newText]);

  const stats = useMemo(() => {
    let added = 0;
    let removed = 0;
    let unchanged = 0;

    diffResult.forEach((segments) => {
      segments.forEach((seg) => {
        if (seg.type === "added") added++;
        else if (seg.type === "removed") removed++;
        else unchanged++;
      });
    });

    return { added, removed, unchanged };
  }, [diffResult]);

  return (
    <div>
      {title && (
        <div style={{ marginBottom: 12, display: "flex", gap: 16 }}>
          <Text strong>{title}</Text>
          <Space size="small">
            <Tag color="green">+{stats.added} 行新增</Tag>
            <Tag color="red">-{stats.removed} 行删除</Tag>
            <Tag color="default">{stats.unchanged} 行不变</Tag>
          </Space>
        </div>
      )}
      <div
        style={{
          fontFamily: "monospace",
          fontSize: 13,
          lineHeight: 1.6,
          backgroundColor: "#fafafa",
          border: "1px solid #e8e8e8",
          borderRadius: 6,
          padding: 12,
          maxHeight: 500,
          overflow: "auto",
        }}
      >
        {diffResult.map((segments, lineIdx) => (
          <div key={lineIdx}>
            {segments.map((seg, segIdx) => (
              <span
                key={segIdx}
                style={{
                  backgroundColor:
                    seg.type === "added"
                      ? "#d4edda"
                      : seg.type === "removed"
                        ? "#f8d7da"
                        : "transparent",
                  textDecoration: seg.type === "removed" ? "line-through" : "none",
                  color: seg.type === "removed" ? "#999" : "inherit",
                }}
              >
                {seg.type === "added" && "+ "}
                {seg.type === "removed" && "- "}
                {seg.type === "unchanged" && "  "}
                {seg.content}
              </span>
            ))}
          </div>
        ))}
      </div>
    </div>
  );
}
