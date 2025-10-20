import { useMemo } from 'react';
import {
  TrendingUp,
  Activity,
  BarChart3,
  PieChart,
} from 'lucide-react';

interface ChartProps {
  data: any;
  title: string;
  type: 'line' | 'bar' | 'pie' | 'area';
}

export function SimpleChart({ data, title, type }: ChartProps) {
  if (!data || !data.labels || !data.datasets || !data.datasets[0] || !data.datasets[0].data) {
    return (
      <div className="card p-6">
        <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">{title}</h3>
        <p className="text-gray-500 dark:text-gray-400">لا توجد بيانات</p>
      </div>
    );
  }

  const maxValue = useMemo(() => {
    if (!data.datasets[0]?.data || data.datasets[0].data.length === 0) return 100;
    const max = Math.max(...data.datasets[0].data, 10);
    return max > 0 ? max : 100;
  }, [data]);

  return (
    <div className="card p-6">
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-lg font-semibold text-gray-900 dark:text-white">
          {title}
        </h3>
        {type === 'line' && <TrendingUp className="w-5 h-5 text-primary-600" />}
        {type === 'bar' && <BarChart3 className="w-5 h-5 text-primary-600" />}
        {type === 'pie' && <PieChart className="w-5 h-5 text-primary-600" />}
        {type === 'area' && <Activity className="w-5 h-5 text-primary-600" />}
      </div>

      <div className="space-y-2">
        {type === 'bar' && (
          <div className="space-y-3">
            {data.labels.map((label: string, index: number) => {
              const value = data.datasets[0].data[index];
              const percentage = (value / maxValue) * 100;

              return (
                <div key={index}>
                  <div className="flex justify-between text-sm mb-1">
                    <span className="text-gray-700 dark:text-gray-300">{label}</span>
                    <span className="font-medium text-gray-900 dark:text-white">{value}</span>
                  </div>
                  <div className="w-full bg-gray-200 dark:bg-gray-700 rounded-full h-2">
                    <div
                      className="bg-primary-600 h-2 rounded-full transition-all duration-300"
                      style={{ width: `${percentage}%` }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
        )}

        {type === 'pie' && (
          <div className="space-y-2">
            {data.labels.map((label: string, index: number) => {
              const value = data.datasets[0].data[index];
              const total = data.datasets[0].data.reduce((a: number, b: number) => a + b, 0);
              const percentage = total > 0 ? ((value / total) * 100).toFixed(1) : '0.0';

              const colors = ['#3b82f6', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6'];
              const bgColor = data.datasets[0].backgroundColor 
                ? (Array.isArray(data.datasets[0].backgroundColor) 
                    ? data.datasets[0].backgroundColor[index] 
                    : data.datasets[0].backgroundColor)
                : colors[index % colors.length];

              return (
                <div key={index} className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <div
                      className="w-3 h-3 rounded-full"
                      style={{ backgroundColor: bgColor }}
                    />
                    <span className="text-sm text-gray-700 dark:text-gray-300">{label}</span>
                  </div>
                  <div className="text-sm font-medium text-gray-900 dark:text-white">
                    {percentage}% ({value})
                  </div>
                </div>
              );
            })}
          </div>
        )}

        {(type === 'line' || type === 'area') && (
          <div className="h-48 flex items-end gap-1">
            {data.datasets[0].data.map((value: number, index: number) => {
              const height = (value / maxValue) * 100;

              return (
                <div key={index} className="flex-1 flex flex-col items-center">
                  <div
                    className="w-full bg-primary-600 rounded-t transition-all duration-300 hover:bg-primary-700"
                    style={{ height: `${height}%` }}
                    title={`${data.labels[index]}: ${value}`}
                  />
                  <span className="text-xs text-gray-500 mt-1 transform -rotate-45 origin-top-left">
                    {data.labels[index]}
                  </span>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}

export function StatsCard({ title, value, icon: Icon, trend }: any) {
  return (
    <div className="card p-6">
      <div className="flex items-center justify-between">
        <div>
          <p className="text-sm text-gray-600 dark:text-gray-400">{title}</p>
          <p className="text-3xl font-bold text-gray-900 dark:text-white mt-1">{value}</p>
          {trend && (
            <p className={`text-sm mt-2 ${trend > 0 ? 'text-green-600' : 'text-red-600'}`}>
              {trend > 0 ? '↑' : '↓'} {Math.abs(trend)}%
            </p>
          )}
        </div>
        <Icon className="w-12 h-12 text-primary-600" />
      </div>
    </div>
  );
}

