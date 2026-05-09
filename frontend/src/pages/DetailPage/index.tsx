import { Card, Empty } from "antd";
import { useParams } from "react-router-dom";

export default function DetailPage() {
  const { id: _id } = useParams<{ id: string }>();

  return (
    <Card title={`审核详情 #${_id}`}>
      <Empty description="详情页开发中" />
    </Card>
  );
}
