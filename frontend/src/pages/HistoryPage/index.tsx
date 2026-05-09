import { Card, Table, Space, Select, DatePicker } from "antd";

const { RangePicker } = DatePicker;

export default function HistoryPage() {
  return (
    <Card title="历史记录">
      <Space style={{ marginBottom: 16 }}>
        <Select placeholder="平台筛选" allowClear style={{ width: 120 }} />
        <Select placeholder="等级筛选" allowClear style={{ width: 120 }} />
        <RangePicker />
      </Space>
      <Table
        columns={[
          { title: "ID", dataIndex: "id", key: "id", width: 80 },
          { title: "平台", dataIndex: "platform", key: "platform", width: 100 },
          { title: "类型", dataIndex: "contentType", key: "contentType", width: 100 },
          { title: "评分", dataIndex: "score", key: "score", width: 80 },
          { title: "等级", dataIndex: "grade", key: "grade", width: 80 },
          { title: "时间", dataIndex: "createdAt", key: "createdAt" },
        ]}
        dataSource={[]}
      />
    </Card>
  );
}
