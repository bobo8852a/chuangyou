import { Card, Row, Col, Statistic } from "antd";
import { AuditOutlined, CheckCircleOutlined, RiseOutlined } from "@ant-design/icons";

export default function StatsPage() {
  return (
    <Card title="统计报表">
      <Row gutter={16}>
        <Col span={6}>
          <Card>
            <Statistic title="累计审核" value={0} prefix={<AuditOutlined />} />
          </Card>
        </Col>
        <Col span={6}>
          <Card>
            <Statistic title="A级以上" value={0} prefix={<CheckCircleOutlined />} />
          </Card>
        </Col>
        <Col span={6}>
          <Card>
            <Statistic title="平均分" value={0} prefix={<RiseOutlined />} />
          </Card>
        </Col>
        <Col span={6}>
          <Card>
            <Statistic title="今日审核" value={0} prefix={<AuditOutlined />} />
          </Card>
        </Col>
      </Row>
    </Card>
  );
}
