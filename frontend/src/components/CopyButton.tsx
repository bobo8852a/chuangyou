import { Button, message, Tooltip } from "antd";
import { CopyOutlined } from "@ant-design/icons";

interface CopyButtonProps {
  text: string;
}

export default function CopyButton({ text }: CopyButtonProps) {
  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(text);
      message.success("已复制到剪贴板");
    } catch {
      message.error("复制失败");
    }
  };

  return (
    <Tooltip title="一键复制">
      <Button icon={<CopyOutlined />} onClick={handleCopy}>
        复制
      </Button>
    </Tooltip>
  );
}
