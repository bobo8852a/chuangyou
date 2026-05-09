import { Link, Outlet, useLocation } from "react-router-dom";
import { Layout, Menu } from "antd";
import {
  AuditOutlined,
  HistoryOutlined,
  BarChartOutlined,
  SettingOutlined,
} from "@ant-design/icons";

const { Header, Sider, Content } = Layout;

const menuItems = [
  { key: "/", icon: <AuditOutlined />, label: <Link to="/">内容审核</Link> },
  { key: "/history", icon: <HistoryOutlined />, label: <Link to="/history">历史记录</Link> },
  { key: "/stats", icon: <BarChartOutlined />, label: <Link to="/stats">统计报表</Link> },
  { key: "/settings", icon: <SettingOutlined />, label: <Link to="/settings">系统设置</Link> },
];

export default function AppLayout() {
  const location = useLocation();

  return (
    <Layout style={{ minHeight: "100vh" }}>
      <Sider breakpoint="lg" collapsedWidth="0">
        <div style={{ height: 32, margin: 16, color: "#fff", fontSize: 18, fontWeight: 700, textAlign: "center" }}>
          GEO-API
        </div>
        <Menu
          theme="dark"
          mode="inline"
          selectedKeys={[location.pathname === "/" ? "/" : `/${location.pathname.split("/")[1]}`]}
          items={menuItems}
        />
      </Sider>
      <Layout>
        <Header style={{ background: "#fff", padding: "0 24px", fontSize: 16, fontWeight: 600 }}>
          DSO/SEO/GEO 内容审核平台
        </Header>
        <Content style={{ margin: 24 }}>
          <div className="content-wrapper">
            <Outlet />
          </div>
        </Content>
      </Layout>
    </Layout>
  );
}
