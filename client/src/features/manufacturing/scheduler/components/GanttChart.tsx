/**
 * Gantt Chart Component
 * Main timeline visualization for scheduled operations
 */
import React, { useMemo } from 'react';
import { Spin } from 'antd';
import type { Dayjs } from 'dayjs';
import type { ManufacturingOrderOperation, WorkCenter } from '@/types/manufacturing';
import { WorkCenterRow } from './WorkCenterRow';
import {
  generateTimeMarkers,
  datetimeToPixel,
  type TimelineConfig,
  formatTimelineLabel,
} from '../utils/schedulerUtils';

interface GanttChartProps {
  workCenters: WorkCenter[];
  operations: ManufacturingOrderOperation[];
  startDate: Dayjs;
  endDate: Dayjs;
  pixelsPerHour?: number;
  onReschedule?: (operationId: number, newStart: string) => void;
  onOperationClick?: (operation: ManufacturingOrderOperation) => void;
  isLoading?: boolean;
}

const ROW_HEIGHT = 60;
const HEADER_HEIGHT = 40;

export const GanttChart: React.FC<GanttChartProps> = ({
  workCenters,
  operations,
  startDate,
  endDate,
  pixelsPerHour = 40,
  onReschedule,
  onOperationClick,
  isLoading,
}) => {
  const timelineConfig: TimelineConfig = useMemo(
    () => ({
      startDate,
      endDate,
      pixelsPerHour,
      workDayStartHour: 8,
      workDayEndHour: 17,
    }),
    [startDate, endDate, pixelsPerHour]
  );

  const timeMarkers = useMemo(
    () => generateTimeMarkers(startDate, endDate, 'hour'),
    [startDate, endDate]
  );

  const totalWidth = useMemo(() => {
    const hours = endDate.diff(startDate, 'hour');
    return hours * pixelsPerHour;
  }, [startDate, endDate, pixelsPerHour]);

  const labeledMarkers = useMemo(
    () => timeMarkers.filter((marker) => pixelsPerHour >= 40 || marker.hour() % 6 === 0),
    [pixelsPerHour, timeMarkers]
  );

  // Group operations by work center
  const operationsByWorkCenter = useMemo(() => {
    const grouped: Record<number, ManufacturingOrderOperation[]> = {};
    operations.forEach((op) => {
      if (!grouped[op.work_center_id]) {
        grouped[op.work_center_id] = [];
      }
      grouped[op.work_center_id].push(op);
    });
    return grouped;
  }, [operations]);

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <Spin size="large" />
      </div>
    );
  }

  return (
    <div className="relative max-h-[600px] overflow-auto rounded-lg border border-border bg-card">
      <div className="relative" style={{ width: `${192 + totalWidth}px`, minWidth: '100%' }}>
        {/* Timeline Header */}
        <div className="bg-muted sticky top-0 z-30 flex border-b border-border">
          <div className="bg-muted sticky left-0 z-40 w-48 flex-shrink-0 border-r border-border p-2 font-semibold">
            Work Centers
          </div>
          <div className="relative flex-none" style={{ height: `${HEADER_HEIGHT}px`, width: `${totalWidth}px` }}>
            {labeledMarkers.map((marker, index) => {
              const x = datetimeToPixel(marker.toISOString(), timelineConfig);
              const isNoonOrMidnight = marker.hour() === 0 || marker.hour() === 12;

              return (
                <div
                  key={index}
                  className="absolute flex flex-col items-center"
                  style={{ left: `${x}px`, top: 0 }}
                >
                  <div
                    className={`whitespace-nowrap text-xs ${isNoonOrMidnight ? 'font-semibold' : 'text-muted-foreground'
                      }`}
                  >
                    {formatTimelineLabel(marker, 'hour')}
                  </div>
                  {marker.hour() === 0 && (
                    <div className="text-muted-foreground text-xs font-medium">
                      {marker.format('MMM DD')}
                    </div>
                  )}
                </div>
              );
            })}
        </div>
        </div>

        {/* Work Center Rows and contained timeline grid */}
        <div className="relative min-h-44">
          <div className="pointer-events-none absolute inset-y-0 left-48 z-0" style={{ width: `${totalWidth}px` }}>
          {timeMarkers.map((marker, index) => {
            const x = datetimeToPixel(marker.toISOString(), timelineConfig);
            const isDay = marker.hour() === 0;

            return (
              <div
                key={index}
                className="absolute inset-y-0 border-l"
                style={{
                  left: `${x}px`,
                  borderColor: isDay ? 'var(--border)' : 'color-mix(in oklch, var(--border) 45%, transparent)',
                  borderWidth: isDay ? '1px' : '1px',
                }}
              />
            );
          })}
          </div>
          {workCenters.length === 0 ? (
            <div className="relative z-10 grid min-h-44 place-items-center pl-48">
              <div className="bg-card/90 rounded-lg border border-dashed px-6 py-5 text-center backdrop-blur-sm">
                <p className="text-sm font-medium">No work centers in this view</p>
                <p className="text-muted-foreground mt-1 text-xs">Adjust the date or work-center filter to load scheduled operations.</p>
              </div>
            </div>
          ) : workCenters.map((workCenter) => (
            <WorkCenterRow
              key={workCenter.id}
              workCenter={workCenter}
              operations={operationsByWorkCenter[workCenter.id] || []}
              timelineConfig={timelineConfig}
              timelineWidth={totalWidth}
              rowHeight={ROW_HEIGHT}
              onReschedule={onReschedule}
              onOperationClick={onOperationClick}
            />
          ))}
        </div>
      </div>
    </div>
  );
};

