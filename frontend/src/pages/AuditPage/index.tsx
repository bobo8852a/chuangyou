import { useState } from "react";
import {
  Button,
  Card,
  Descriptions,
  Form,
  Input,
  message,
  Select,
  Space,
  Spin,
  Statistic,
  Tabs,
  Tag,
  Typography,
} from "antd";
import {
  SendOutlined,
  EditOutlined,
  CheckCircleOutlined,
  CloseCircleOutlined,
  WarningOutlined,
} from "@ant-design/icons";
import { submitAudit, rewriteContent } from "@/api/audit";
import type { AuditResponse, RewriteResponse, RuleResult } from "@/types/audit";
import GradeTag from "@/components/GradeTag";
import CopyButton from "@/components/CopyButton";
import MarkdownPreview from "@/components/MarkdownPreview";
import DiffViewer from "@/components/DiffViewer";

const { TextArea } = Input;
const { Title, Text, Paragraph } = Typography;

export default function AuditPage() {
  const [form] = Form.useForm();
  const [loading, setLoading] = useState(false);
  const [rewriting, setRewriting] = useState(false);
  const [auditResult, setAuditResult] = useState<AuditResponse | null>(null);
  const [rewriteResult, setRewriteResult] = useState<RewriteResponse | null>(null);

  const handleSubmit = async () => {
    const values = await form.validateFields().catch(() => null);
    if (!values) return;

    setLoading(true);
    setAuditResult(null);
    setRewriteResult(null);

    try {
      const res = await submitAudit({
        title: values.title,
        body: values.body,
        platform: values.platform,
        content_type: values.contentType,
        industry: values.industry,
        keywords: values.keywords || [],
      });
      setAuditResult(res);
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "审核失败";
      message.error(msg);
    } finally {
      setLoading(false);
    }
  };

  const handleRewrite = async () => {
    if (!auditResult) return;
    const values = form.getFieldsValue();
    setRewriting(true);

    try {
      const res = await rewriteContent({
        title: values.title,
        body: values.body,
        platform: values.platform,
        content_type: values.contentType,
        industry: values.industry,
        keywords: values.keywords || [],
        focus_issues: auditResult.suggestions || [],
      });
      setRewriteResult(res);
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "改写失败";
      message.error(msg);
    } finally {
      setRewriting(false);
    }
  };

  const renderResultCard = (result: RuleResult, type: "error" | "warning") => (
    <Card
      key={result.rule_id}
      size="small"
      style={{ marginBottom: 8 }}
      title={
        <Space>
          {type === "error" ? (
            <CloseCircleOutlined style={{ color: "#ff4d4f" }} />
          ) : (
            <WarningOutlined style={{ color: "#faad14" }} />
          )}
          <Text strong>{result.rule_id}</Text>
        </Space>
      }
    >
      <Paragraph>{result.message}</Paragraph>
      {result.suggestions.length > 0 && (
        <Paragraph type="secondary">
          建议: {result.suggestions.join("；")}
        </Paragraph>
      )}
    </Card>
  );

  return (
    <div style={{ display: "grid", gridTemplateColumns: "480px 1fr", gap: 24 }}>
      <Card title="提交审核" style={{ height: "fit-content", position: "sticky", top: 24 }}>
        <Form form={form} layout="vertical">
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 12 }}>
            <Form.Item label="目标平台" name="platform" initialValue="douyin" rules={[{ required: true }]}>
              <Select
                options={[
                  { value: "douyin", label: "抖音" },
                  { value: "wechat", label: "公众号" },
                  { value: "xiaohongshu", label: "小红书" },
                  { value: "baijiahao", label: "百家号" },
                  { value: "shipinhao", label: "视频号" },
                ]}
              />
            </Form.Item>
            <Form.Item label="内容类型" name="contentType" initialValue="copywriting" rules={[{ required: true }]}>
              <Select
                options={[
                  { value: "copywriting", label: "文案类" },
                  { value: "video_script", label: "视频脚本类" },
                ]}
              />
            </Form.Item>
            <Form.Item label="行业" name="industry">
              <Select
                allowClear
                placeholder="可选"
                options={[
                  { value: "local_life", label: "本地生活" },
                  { value: "beauty", label: "美妆护肤" },
                  { value: "education", label: "教育培训" },
                  { value: "travel", label: "旅游攻略" },
                  { value: "ecommerce", label: "电商带货" },
                ]}
              />
            </Form.Item>
          </div>
          <Form.Item label="核心关键词" name="keywords">
            <Select mode="tags" placeholder="输入关键词后回车添加" />
          </Form.Item>
          <Form.Item
            label="标题"
            name="title"
            rules={[{ required: true, message: "请输入标题" }, { max: 200 }]}
          >
            <Input placeholder="输入内容标题" />
          </Form.Item>
          <Form.Item
            label="正文内容"
            name="body"
            rules={[{ required: true, message: "请输入正文" }, { max: 50000 }]}
          >
            <TextArea rows={10} placeholder="请粘贴待审核的文案或脚本正文..." />
          </Form.Item>
          <Form.Item>
            <Button type="primary" icon={<SendOutlined />} onClick={handleSubmit} loading={loading} block>
              提交审核
            </Button>
          </Form.Item>
        </Form>
      </Card>

      <div style={{ minHeight: 400 }}>
        {loading && (
          <Card>
            <div style={{ textAlign: "center", padding: 80 }}>
              <Spin size="large" tip="正在审核中...">
                <div style={{ paddingTop: 40 }} />
              </Spin>
            </div>
          </Card>
        )}

        {!loading && !auditResult && (
          <Card title="审核结果">
            <div style={{ color: "#999", textAlign: "center", padding: 80 }}>
              提交文案后将在此显示审核报告、评分和改写建议
            </div>
          </Card>
        )}

        {auditResult && (
          <>
            <Card
              title="审核报告"
              extra={<GradeTag grade={auditResult.grade} />}
              style={{ marginBottom: 16 }}
            >
              <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 16, marginBottom: 16 }}>
                <Statistic
                  title="综合得分"
                  value={auditResult.total_score}
                  suffix="分"
                  valueStyle={{ color: auditResult.passed ? "#52c41a" : "#ff4d4f", fontSize: 28 }}
                  precision={1}
                />
                <Statistic title="DSO 得分" value={auditResult.dso_score} suffix="分" precision={1} />
                <Statistic title="SEO 得分" value={auditResult.seo_score} suffix="分" precision={1} />
                <Statistic title="GEO 得分" value={auditResult.geo_score} suffix="分" precision={1} />
              </div>

              <Descriptions size="small" column={2}>
                <Descriptions.Item label="审核结果">
                  {auditResult.passed ? (
                    <Tag icon={<CheckCircleOutlined />} color="success">通过</Tag>
                  ) : (
                    <Tag icon={<CloseCircleOutlined />} color="error">未通过</Tag>
                  )}
                </Descriptions.Item>
                <Descriptions.Item label="审核时间">
                  {new Date(auditResult.created_at).toLocaleString()}
                </Descriptions.Item>
              </Descriptions>
            </Card>

            {(auditResult.errors.length > 0 || auditResult.warnings.length > 0) && (
              <Card title="问题详情" style={{ marginBottom: 16 }}>
                {auditResult.errors.length > 0 && (
                  <>
                    <Title level={5} style={{ color: "#ff4d4f" }}>
                      <CloseCircleOutlined /> 错误项 ({auditResult.errors.length})
                    </Title>
                    {auditResult.errors.map((e) => renderResultCard(e, "error"))}
                  </>
                )}

                {auditResult.warnings.length > 0 && (
                  <>
                    <Title level={5} style={{ color: "#faad14", marginTop: 16 }}>
                      <WarningOutlined /> 警告项 ({auditResult.warnings.length})
                    </Title>
                    {auditResult.warnings.map((w) => renderResultCard(w, "warning"))}
                  </>
                )}
              </Card>
            )}

            {auditResult.suggestions.length > 0 && (
              <Card title="改进建议" style={{ marginBottom: 16 }}>
                <ul style={{ margin: 0, paddingLeft: 20 }}>
                  {auditResult.suggestions.map((s, i) => (
                    <li key={i} style={{ marginBottom: 4 }}>
                      <Text>{s}</Text>
                    </li>
                  ))}
                </ul>
              </Card>
            )}

            <Card
              title="内容改写"
              extra={
                <Button
                  type="primary"
                  icon={<EditOutlined />}
                  onClick={handleRewrite}
                  loading={rewriting}
                >
                  一键改写
                </Button>
              }
              style={{ marginBottom: 16 }}
            >
              {rewriting && (
                <div style={{ textAlign: "center", padding: 40 }}>
                  <Spin tip="AI 正在改写内容...">
                    <div style={{ paddingTop: 40 }} />
                  </Spin>
                </div>
              )}

              {!rewriting && !rewriteResult && (
                <Text type="secondary">点击"一键改写"按钮，AI 将根据审核报告自动优化内容</Text>
              )}

              {rewriteResult && (
                <>
                  <div style={{ marginBottom: 16, display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 16 }}>
                    <Statistic
                      title="改写后得分"
                      value={rewriteResult.total_score}
                      suffix="分"
                      valueStyle={{ color: rewriteResult.passed ? "#52c41a" : "#ff4d4f", fontSize: 24 }}
                      precision={1}
                    />
                    <Statistic title="DSO 得分" value={rewriteResult.dso_score} suffix="分" precision={1} />
                    <Statistic title="SEO 得分" value={rewriteResult.seo_score} suffix="分" precision={1} />
                    <Statistic title="GEO 得分" value={rewriteResult.geo_score} suffix="分" precision={1} />
                  </div>
                  <Tabs
                    items={[
                      {
                        key: "diff",
                        label: "改写对比",
                        children: (
                          <div>
                            <Title level={5} style={{ marginBottom: 12 }}>标题对比</Title>
                            <DiffViewer
                              oldText={rewriteResult.original_title}
                              newText={rewriteResult.rewritten_title}
                            />
                            <Title level={5} style={{ marginTop: 16, marginBottom: 12 }}>正文对比</Title>
                            <DiffViewer
                              oldText={rewriteResult.original_body}
                              newText={rewriteResult.rewritten_body}
                            />
                          </div>
                        ),
                      },
                      {
                        key: "rewritten",
                        label: "改写后内容",
                        children: (
                          <div>
                            <div style={{ marginBottom: 12, display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                              <Title level={5} style={{ margin: 0 }}>标题: {rewriteResult.rewritten_title}</Title>
                              <CopyButton text={`${rewriteResult.rewritten_title}\n\n${rewriteResult.rewritten_body}`} />
                            </div>
                            <MarkdownPreview content={rewriteResult.rewritten_body} />
                          </div>
                        ),
                      },
                      {
                        key: "original",
                        label: "原始内容",
                        children: (
                          <div>
                            <Title level={5}>标题: {rewriteResult.original_title}</Title>
                            <MarkdownPreview content={rewriteResult.original_body} />
                          </div>
                        ),
                      },
                      {
                        key: "changes",
                        label: `修改说明 (${rewriteResult.changes.length})`,
                        children: (
                          <ul style={{ paddingLeft: 20 }}>
                            {rewriteResult.changes.length === 0 && (
                              <Text type="secondary">无修改记录</Text>
                            )}
                            {rewriteResult.changes.map((ch, i) => (
                              <li key={i} style={{ marginBottom: 8 }}>
                                {typeof ch === "string" ? (
                                  <Text>{ch}</Text>
                                ) : (
                                  <>
                                    <Tag>{ch.field || ch.reason?.slice(0, 10)}</Tag>
                                    <Text>{ch.reason || ch.after || JSON.stringify(ch)}</Text>
                                  </>
                                )}
                              </li>
                            ))}
                          </ul>
                        ),
                      },
                    ]}
                  />
                </>
              )}
            </Card>
          </>
        )}
      </div>
    </div>
  );
}
