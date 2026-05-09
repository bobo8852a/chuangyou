import { useEffect, useState } from "react";
import {
  Alert,
  Button,
  Card,
  Descriptions,
  Form,
  Input,
  InputNumber,
  message,
  Select,
  Space,
  Spin,
  Tag,
  Typography,
} from "antd";
import {
  ApiOutlined,
  CheckCircleOutlined,
  CloseCircleOutlined,
  EyeOutlined,
  EyeInvisibleOutlined,
  SaveOutlined,
} from "@ant-design/icons";
import { getLLMConfig, testLLMConnection, updateLLMConfig } from "@/api/llm";
import type { LLMConfigResponse, LLMTestResponse } from "@/api/llm";

const { Text } = Typography;
const { Password } = Input;

const LLM_PROVIDERS = [
  { value: "deepseek", label: "DeepSeek (推荐)", defaultUrl: "https://api.deepseek.com/v1" },
  { value: "doubao", label: "豆包 (字节跳动)", defaultUrl: "https://ark.cn-beijing.volces.com/api/v3" },
  { value: "qianwen", label: "通义千问 (阿里云)", defaultUrl: "https://dashscope.aliyuncs.com/compatible-mode/v1" },
  { value: "openai", label: "OpenAI", defaultUrl: "https://api.openai.com/v1" },
];

export default function SettingsPage() {
  const [form] = Form.useForm();
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [testing, setTesting] = useState(false);
  const [config, setConfig] = useState<LLMConfigResponse | null>(null);
  const [testResult, setTestResult] = useState<LLMTestResponse | null>(null);

  useEffect(() => {
    loadConfig();
  }, []);

  const loadConfig = async () => {
    setLoading(true);
    try {
      const res = await getLLMConfig();
      setConfig(res);
      form.setFieldsValue({
        provider: res.provider,
        model: res.model,
        base_url: res.base_url,
        max_tokens: res.max_tokens,
      });
    } catch {
      message.error("加载配置失败");
    } finally {
      setLoading(false);
    }
  };

  const handleSave = async () => {
    try {
      setSaving(true);
      const values = await form.validateFields();
      const res = await updateLLMConfig({
        provider: values.provider,
        model: values.model,
        api_key: values.api_key || undefined,
        base_url: values.base_url,
        max_tokens: values.max_tokens,
      });
      setConfig({
        provider: res.provider,
        model: res.model,
        base_url: res.base_url,
        has_api_key: res.has_api_key,
        max_tokens: res.max_tokens,
      });
      message.success("配置已保存");
      form.setFieldValue("api_key", "");
    } catch {
      message.error("保存失败");
    } finally {
      setSaving(false);
    }
  };

  const handleTest = async () => {
    setTesting(true);
    setTestResult(null);
    try {
      const res = await testLLMConnection({
        test_prompt: "请回复'连接成功'三个字",
      });
      setTestResult(res);
      if (res.success) {
        message.success(res.message);
      } else {
        message.error(res.message);
      }
    } catch {
      const msg = "测试失败";
      message.error(msg);
      setTestResult({
        success: false,
        message: msg,
        model: "",
        response_preview: "",
        tokens_used: 0,
      });
    } finally {
      setTesting(false);
    }
  };

  const handleProviderChange = (provider: string) => {
    const selected = LLM_PROVIDERS.find((p) => p.value === provider);
    if (selected) {
      form.setFieldsValue({
        base_url: selected.defaultUrl,
        model: provider === "deepseek" ? "deepseek-chat" : "",
      });
    }
  };

  if (loading) {
    return (
      <Card>
        <div style={{ textAlign: "center", padding: 80 }}>
          <Spin size="large">
            <div style={{ paddingTop: 40 }}>加载配置中...</div>
          </Spin>
        </div>
      </Card>
    );
  }

  return (
    <div style={{ maxWidth: 800, margin: "0 auto" }}>
      <Card title="AI 模型配置" style={{ marginBottom: 24 }}>
        <Alert
          message="配置说明"
          description="请配置您的 AI 模型 API 密钥。系统默认使用 DeepSeek 模型，您也可以切换到其他兼容 OpenAI API 格式的模型服务。"
          type="info"
          showIcon
          style={{ marginBottom: 24 }}
        />

        {config && (
          <Descriptions size="small" column={2} style={{ marginBottom: 24 }}>
            <Descriptions.Item label="当前状态">
              {config.has_api_key ? (
                <Tag icon={<CheckCircleOutlined />} color="success">已配置</Tag>
              ) : (
                <Tag icon={<CloseCircleOutlined />} color="error">未配置</Tag>
              )}
            </Descriptions.Item>
            <Descriptions.Item label="当前模型">{config.model}</Descriptions.Item>
            <Descriptions.Item label="API 地址">{config.base_url}</Descriptions.Item>
            <Descriptions.Item label="最大 Token">{config.max_tokens}</Descriptions.Item>
          </Descriptions>
        )}

        <Form form={form} layout="vertical">
          <Form.Item label="模型提供商" name="provider" initialValue="deepseek">
            <Select
              options={LLM_PROVIDERS.map((p) => ({ value: p.value, label: p.label }))}
              onChange={handleProviderChange}
            />
          </Form.Item>

          <Form.Item
            label="API 密钥"
            name="api_key"
            extra="留空则保持原有密钥不变，输入新值将覆盖原有配置"
          >
            <Password
              placeholder={config?.has_api_key ? "已配置，输入新值将覆盖" : "请输入 API Key"}
              iconRender={(visible) => (visible ? <EyeOutlined /> : <EyeInvisibleOutlined />)}
            />
          </Form.Item>

          <Form.Item
            label="模型名称"
            name="model"
            rules={[{ required: true, message: "请输入模型名称" }]}
          >
            <Input placeholder="如: deepseek-chat, gpt-4o, qwen-turbo" />
          </Form.Item>

          <Form.Item
            label="API 基础地址"
            name="base_url"
            rules={[{ required: true, message: "请输入 API 地址" }]}
          >
            <Input placeholder="https://api.deepseek.com/v1" />
          </Form.Item>

          <Form.Item
            label="最大 Token 数"
            name="max_tokens"
            initialValue={4096}
            rules={[{ required: true, message: "请输入最大 Token 数" }]}
          >
            <InputNumber min={100} max={32000} style={{ width: "100%" }} />
          </Form.Item>

          <Form.Item>
            <Space>
              <Button type="primary" icon={<SaveOutlined />} onClick={handleSave} loading={saving}>
                保存配置
              </Button>
              <Button
                icon={<ApiOutlined />}
                onClick={handleTest}
                loading={testing}
                disabled={!config?.has_api_key}
              >
                测试连接
              </Button>
            </Space>
          </Form.Item>
        </Form>
      </Card>

      {testResult && (
        <Card title="测试结果" size="small">
          <Alert
            message={testResult.success ? "连接成功" : "连接失败"}
            description={
              <div>
                <p>{testResult.message}</p>
                {testResult.success && (
                  <>
                    <p>
                      <Text strong>模型:</Text> {testResult.model}
                    </p>
                    <p>
                      <Text strong>响应预览:</Text>
                    </p>
                    <pre style={{ background: "#f5f5f5", padding: 12, borderRadius: 4 }}>
                      {testResult.response_preview}
                    </pre>
                    <p>
                      <Text strong>Token 消耗:</Text> {testResult.tokens_used}
                    </p>
                  </>
                )}
              </div>
            }
            type={testResult.success ? "success" : "error"}
            showIcon
          />
        </Card>
      )}
    </div>
  );
}
