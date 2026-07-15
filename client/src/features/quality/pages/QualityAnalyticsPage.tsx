import { Card, Row, Col, Typography, Select, DatePicker, Empty } from 'antd';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, LineChart, Line, ComposedChart } from 'recharts';
import { useQualityDashboard, useQualityTrend } from '../hooks/useQualityMetrics';

const { RangePicker } = DatePicker;

const QualityAnalyticsPage = () => {
  const { data, isLoading } = useQualityDashboard(30);
  const { data: fpyTrend = [], isLoading: loadingFpy } = useQualityTrend('fpy');
  const { data: defectTrend = [], isLoading: loadingDefects } = useQualityTrend('defect_rate');

  const fpyData = fpyTrend.map((point) => ({ date: point.date, fpy: point.value }));
  const defectData = defectTrend.map((point) => ({ date: point.date, defects: point.value }));
  const defectBreakdown = data?.trends?.defect_breakdown ?? {};
  const defectTotal = Object.values(defectBreakdown).reduce((sum, value) => sum + Number(value || 0), 0);
  let cumulativeCount = 0;
  const paretoData = Object.entries(defectBreakdown)
    .map(([name, count]) => ({ name, count: Number(count) || 0 }))
    .sort((left, right) => right.count - left.count)
    .map((item) => {
      cumulativeCount += item.count;
      return {
        ...item,
        cumulative: defectTotal > 0 ? (cumulativeCount / defectTotal) * 100 : 0,
      };
    });

  return (
    <div className="p-6 space-y-6">
      <div className="flex justify-between items-center">
        <div>
          <Typography.Title level={2} style={{ margin: 0 }}>
            Quality Analytics
          </Typography.Title>
          <Typography.Text type="secondary">
            Performance trends and defect analysis
          </Typography.Text>
        </div>
        <div className="flex gap-2">
          <RangePicker />
          <Select defaultValue="all" options={[{ label: 'All Products', value: 'all' }]} className="w-40" />
        </div>
      </div>

      <Row gutter={[24, 24]}>
        <Col xs={24} lg={12}>
          <Card title="First Pass Yield Trend" loading={isLoading || loadingFpy}>
            {fpyData.length === 0 ? <Empty description="No yield trend data available" /> : (
            <div className="h-80 min-h-80 min-w-0 w-full">
              <ResponsiveContainer width="100%" height="100%" minWidth={0} minHeight={320}>
                <LineChart data={fpyData} accessibilityLayer>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="date" />
                  <YAxis domain={[80, 100]} />
                  <Tooltip />
                  <Legend />
                  <Line type="monotone" dataKey="fpy" stroke="#3f8600" name="FPY %" strokeWidth={2} />
                </LineChart>
              </ResponsiveContainer>
            </div>
            )}
          </Card>
        </Col>

        <Col xs={24} lg={12}>
          <Card title="Defect Rate Trend" loading={isLoading || loadingDefects}>
            {defectData.length === 0 ? <Empty description="No defect trend data available" /> : (
            <div className="h-80 min-h-80 min-w-0 w-full">
              <ResponsiveContainer width="100%" height="100%" minWidth={0} minHeight={320}>
                <BarChart data={defectData} accessibilityLayer>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="date" />
                  <YAxis />
                  <Tooltip />
                  <Legend />
                  <Bar dataKey="defects" fill="#cf1322" name="Defect Count" />
                </BarChart>
              </ResponsiveContainer>
            </div>
            )}
          </Card>
        </Col>

        <Col xs={24}>
          <Card title="Defect Pareto Analysis" loading={isLoading}>
            {paretoData.length === 0 ? <Empty description="No defect breakdown data available" /> : (
            <div className="h-96 min-h-96 min-w-0 w-full">
              <ResponsiveContainer width="100%" height="100%" minWidth={0} minHeight={384}>
                <ComposedChart data={paretoData} accessibilityLayer>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="name" />
                  <YAxis yAxisId="left" />
                  <YAxis yAxisId="right" orientation="right" domain={[0, 100]} />
                  <Tooltip />
                  <Legend />
                  <Bar yAxisId="left" dataKey="count" fill="#1890ff" name="Defect Count" barSize={40} />
                  <Line yAxisId="right" type="monotone" dataKey="cumulative" stroke="#faad14" name="Cumulative %" strokeWidth={2} />
                </ComposedChart>
              </ResponsiveContainer>
            </div>
            )}
          </Card>
        </Col>
      </Row>
    </div>
  );
};

export default QualityAnalyticsPage;

