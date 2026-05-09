import { Tag } from "antd";

const gradeColorMap: Record<string, string> = {
  S: "purple",
  A: "green",
  B: "blue",
  C: "orange",
  D: "red",
};

interface GradeTagProps {
  grade: string;
}

export default function GradeTag({ grade }: GradeTagProps) {
  return <Tag color={gradeColorMap[grade] || "default"}>{grade}级</Tag>;
}
