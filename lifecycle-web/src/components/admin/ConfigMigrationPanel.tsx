'use client';

import { useState, useEffect } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Progress } from '@/components/ui/progress';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { 
  CheckCircle, 
  XCircle, 
  AlertTriangle, 
  RefreshCw, 
  FileText, 
  Code,
  ArrowRight,
  Zap
} from 'lucide-react';
import { UI_THEME } from '@/lib/config';

interface MigrationStatus {
  migration_active: boolean;
  central_config_loaded: boolean;
  migration_system_available: boolean;
  status: 'active' | 'needs_attention';
}

interface MigrationReport {
  migration_summary: {
    total_files_scanned: number;
    legacy_files_count: number;
    migrated_files_count: number;
    migration_progress_percent: number;
    migration_status: 'complete' | 'in_progress';
  };
  legacy_imports: Array<{
    path: string;
    type: string;
    needs_migration: boolean;
  }>;
  migrated_files: Array<{
    path: string;
    type: string;
    migrated: boolean;
  }>;
  recommendations: Array<{
    type: string;
    message: string;
    action: string;
  }>;
}

export default function ConfigMigrationPanel() {
  const [status, setStatus] = useState<MigrationStatus | null>(null);
  const [report, setReport] = useState<MigrationReport | null>(null);
  const [loading, setLoading] = useState(true);
  const [scanning, setScanning] = useState(false);

  const fetchStatus = async () => {
    try {
      const response = await fetch('/api/v1/config-migration/status');
      if (response.ok) {
        setStatus(await response.json());
      }
    } catch (error) {
      console.error('Failed to fetch migration status:', error);
    }
  };

  const fetchReport = async () => {
    try {
      setScanning(true);
      const response = await fetch('/api/v1/config-migration/report');
      if (response.ok) {
        setReport(await response.json());
      }
    } catch (error) {
      console.error('Failed to fetch migration report:', error);
    } finally {
      setScanning(false);
    }
  };

  useEffect(() => {
    const loadData = async () => {
      await fetchStatus();
      await fetchReport();
      setLoading(false);
    };
    loadData();
  }, []);

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'active':
      case 'complete':
        return <CheckCircle className="w-4 h-4 text-green-500" />;
      case 'in_progress':
        return <AlertTriangle className="w-4 h-4 text-yellow-500" />;
      default:
        return <XCircle className="w-4 h-4 text-red-500" />;
    }
  };

  const getProgressColor = (progress: number) => {
    if (progress >= 95) return UI_THEME.colors.success;
    if (progress >= 75) return UI_THEME.colors.warning;
    return UI_THEME.colors.error;
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center p-8">
        <RefreshCw className="w-6 h-6 animate-spin" style={{ color: UI_THEME.colors.primary }} />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold flex items-center gap-2" style={{ color: UI_THEME.colors.text }}>
            <Zap className="w-6 h-6" style={{ color: UI_THEME.colors.primary }} />
            Config Migration
          </h2>
          <p className="text-sm" style={{ color: UI_THEME.colors.textSecondary }}>
            Legacy constants → Central config migration status
          </p>
        </div>
        <Button 
          onClick={fetchReport} 
          disabled={scanning}
          className="flex items-center gap-2"
          style={{ backgroundColor: UI_THEME.colors.primary }}
        >
          <RefreshCw className={`w-4 h-4 ${scanning ? 'animate-spin' : ''}`} />
          Scan System
        </Button>
      </div>

      {/* Status Overview */}
      {status && (
        <Card style={{ backgroundColor: UI_THEME.colors.surface }}>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Code className="w-5 h-5" />
              Migration System Status
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
              <div>
                <p className="text-sm font-medium" style={{ color: UI_THEME.colors.textSecondary }}>
                  System Status
                </p>
                <Badge 
                  variant={status.status === 'active' ? 'default' : 'destructive'}
                  className="flex items-center gap-1"
                >
                  {getStatusIcon(status.status)}
                  {status.status.toUpperCase()}
                </Badge>
              </div>
              <div>
                <p className="text-sm font-medium" style={{ color: UI_THEME.colors.textSecondary }}>
                  Central Config
                </p>
                <Badge 
                  variant={status.central_config_loaded ? 'default' : 'destructive'}
                  className="flex items-center gap-1"
                >
                  {status.central_config_loaded ? (
                    <CheckCircle className="w-4 h-4 text-green-500" />
                  ) : (
                    <XCircle className="w-4 h-4 text-red-500" />
                  )}
                  {status.central_config_loaded ? 'LOADED' : 'NOT LOADED'}
                </Badge>
              </div>
              <div>
                <p className="text-sm font-medium" style={{ color: UI_THEME.colors.textSecondary }}>
                  Migration Active
                </p>
                <Badge 
                  variant={status.migration_active ? 'default' : 'secondary'}
                  className="flex items-center gap-1"
                >
                  {status.migration_active ? (
                    <CheckCircle className="w-4 h-4 text-green-500" />
                  ) : (
                    <XCircle className="w-4 h-4 text-red-500" />
                  )}
                  {status.migration_active ? 'ACTIVE' : 'INACTIVE'}
                </Badge>
              </div>
              <div>
                <p className="text-sm font-medium" style={{ color: UI_THEME.colors.textSecondary }}>
                  System Available
                </p>
                <Badge 
                  variant={status.migration_system_available ? 'default' : 'destructive'}
                  className="flex items-center gap-1"
                >
                  {status.migration_system_available ? (
                    <CheckCircle className="w-4 h-4 text-green-500" />
                  ) : (
                    <XCircle className="w-4 h-4 text-red-500" />
                  )}
                  {status.migration_system_available ? 'AVAILABLE' : 'UNAVAILABLE'}
                </Badge>
              </div>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Migration Progress */}
      {report && (
        <Card style={{ backgroundColor: UI_THEME.colors.surface }}>
          <CardHeader>
            <CardTitle className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <FileText className="w-5 h-5" />
                Migration Progress
              </div>
              <Badge 
                variant={report.migration_summary.migration_status === 'complete' ? 'default' : 'secondary'}
                className="flex items-center gap-1"
              >
                {getStatusIcon(report.migration_summary.migration_status)}
                {report.migration_summary.migration_status.toUpperCase()}
              </Badge>
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div>
              <div className="flex justify-between text-sm mb-2">
                <span style={{ color: UI_THEME.colors.textSecondary }}>
                  Migration Progress
                </span>
                <span 
                  className="font-mono"
                  style={{ color: getProgressColor(report.migration_summary.migration_progress_percent) }}
                >
                  {report.migration_summary.migration_progress_percent.toFixed(1)}%
                </span>
              </div>
              <Progress 
                value={report.migration_summary.migration_progress_percent} 
                className="h-2"
              />
            </div>
            
            <div className="grid grid-cols-3 gap-4 text-center">
              <div>
                <p className="text-2xl font-bold font-mono" style={{ color: UI_THEME.colors.text }}>
                  {report.migration_summary.total_files_scanned}
                </p>
                <p className="text-sm" style={{ color: UI_THEME.colors.textSecondary }}>
                  Files Scanned
                </p>
              </div>
              <div>
                <p className="text-2xl font-bold font-mono" style={{ color: UI_THEME.colors.success }}>
                  {report.migration_summary.migrated_files_count}
                </p>
                <p className="text-sm" style={{ color: UI_THEME.colors.textSecondary }}>
                  Migrated
                </p>
              </div>
              <div>
                <p className="text-2xl font-bold font-mono" style={{ color: UI_THEME.colors.error }}>
                  {report.migration_summary.legacy_files_count}
                </p>
                <p className="text-sm" style={{ color: UI_THEME.colors.textSecondary }}>
                  Legacy Imports
                </p>
              </div>
            </div>
          </CardContent>
        </Card>
      )}

      <Tabs defaultValue="legacy" className="w-full">
        <TabsList className="grid w-full grid-cols-3">
          <TabsTrigger value="legacy">Legacy Files</TabsTrigger>
          <TabsTrigger value="migrated">Migrated Files</TabsTrigger>
          <TabsTrigger value="recommendations">Recommendations</TabsTrigger>
        </TabsList>

        {/* Legacy Files Tab */}
        <TabsContent value="legacy">
          {report && (
            <Card style={{ backgroundColor: UI_THEME.colors.surface }}>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <AlertTriangle className="w-5 h-5 text-yellow-500" />
                  Legacy Files ({report.legacy_imports.length})
                </CardTitle>
              </CardHeader>
              <CardContent>
                {report.legacy_imports.length === 0 ? (
                  <div className="text-center py-8">
                    <CheckCircle className="w-12 h-12 mx-auto mb-4 text-green-500" />
                    <p className="text-lg font-medium" style={{ color: UI_THEME.colors.text }}>
                      No Legacy Imports Found
                    </p>
                    <p className="text-sm" style={{ color: UI_THEME.colors.textSecondary }}>
                      All files are using central configuration
                    </p>
                  </div>
                ) : (
                  <div className="space-y-2">
                    {report.legacy_imports.map((file, index) => (
                      <div 
                        key={index}
                        className="flex items-center justify-between p-3 rounded-lg"
                        style={{ backgroundColor: UI_THEME.colors.background }}
                      >
                        <div>
                          <p className="font-mono text-sm" style={{ color: UI_THEME.colors.text }}>
                            {file.path}
                          </p>
                          <p className="text-xs" style={{ color: UI_THEME.colors.textSecondary }}>
                            Type: {file.type}
                          </p>
                        </div>
                        <div className="flex items-center gap-2">
                          {file.needs_migration && (
                            <Badge variant="destructive">
                              Needs Migration
                            </Badge>
                          )}
                          <ArrowRight className="w-4 h-4" style={{ color: UI_THEME.colors.textSecondary }} />
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </CardContent>
            </Card>
          )}
        </TabsContent>

        {/* Migrated Files Tab */}
        <TabsContent value="migrated">
          {report && (
            <Card style={{ backgroundColor: UI_THEME.colors.surface }}>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <CheckCircle className="w-5 h-5 text-green-500" />
                  Migrated Files ({report.migrated_files.length})
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-2">
                  {report.migrated_files.slice(0, 10).map((file, index) => (
                    <div 
                      key={index}
                      className="flex items-center justify-between p-3 rounded-lg"
                      style={{ backgroundColor: UI_THEME.colors.background }}
                    >
                      <div>
                        <p className="font-mono text-sm" style={{ color: UI_THEME.colors.text }}>
                          {file.path}
                        </p>
                        <p className="text-xs" style={{ color: UI_THEME.colors.textSecondary }}>
                          Type: {file.type}
                        </p>
                      </div>
                      <CheckCircle className="w-4 h-4 text-green-500" />
                    </div>
                  ))}
                  {report.migrated_files.length > 10 && (
                    <p className="text-center text-sm py-2" style={{ color: UI_THEME.colors.textSecondary }}>
                      ... and {report.migrated_files.length - 10} more files
                    </p>
                  )}
                </div>
              </CardContent>
            </Card>
          )}
        </TabsContent>

        {/* Recommendations Tab */}
        <TabsContent value="recommendations">
          {report && (
            <Card style={{ backgroundColor: UI_THEME.colors.surface }}>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Zap className="w-5 h-5" style={{ color: UI_THEME.colors.primary }} />
                  Recommendations
                </CardTitle>
              </CardHeader>
              <CardContent>
                {report.recommendations.length === 0 ? (
                  <div className="text-center py-8">
                    <CheckCircle className="w-12 h-12 mx-auto mb-4 text-green-500" />
                    <p className="text-lg font-medium" style={{ color: UI_THEME.colors.text }}>
                      No Recommendations
                    </p>
                    <p className="text-sm" style={{ color: UI_THEME.colors.textSecondary }}>
                      Migration system is working perfectly
                    </p>
                  </div>
                ) : (
                  <div className="space-y-4">
                    {report.recommendations.map((rec, index) => (
                      <div 
                        key={index}
                        className="p-4 rounded-lg border-l-4"
                        style={{ 
                          backgroundColor: UI_THEME.colors.background,
                          borderLeftColor: rec.type === 'critical' ? UI_THEME.colors.error : UI_THEME.colors.warning
                        }}
                      >
                        <div className="flex items-start gap-3">
                          {rec.type === 'critical' ? (
                            <XCircle className="w-5 h-5 text-red-500 mt-0.5" />
                          ) : (
                            <AlertTriangle className="w-5 h-5 text-yellow-500 mt-0.5" />
                          )}
                          <div>
                            <p className="font-medium" style={{ color: UI_THEME.colors.text }}>
                              {rec.message}
                            </p>
                            <p className="text-sm mt-1" style={{ color: UI_THEME.colors.textSecondary }}>
                              Action: {rec.action}
                            </p>
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </CardContent>
            </Card>
          )}
        </TabsContent>
      </Tabs>
    </div>
  );
}