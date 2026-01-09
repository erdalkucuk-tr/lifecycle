'use client';

import { useState, useEffect } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { 
  CheckCircle, 
  XCircle, 
  AlertTriangle, 
  RefreshCw, 
  Server, 
  Settings,
  Database,
  Wifi
} from 'lucide-react';
import { UI_THEME } from '@/lib/config';

interface CentralConfigStatus {
  central_config_loaded: boolean;
  system_version: string;
  services_count: number;
  services: string[];
  status: 'active' | 'fallback';
}

interface ServiceHealth {
  services: Record<string, {
    internal_url: string;
    external_url: string;
    port: number;
    health_endpoint: string;
    config_status: 'central' | 'fallback';
  }>;
  overall_status: 'healthy' | 'degraded';
}

interface ConfigSync {
  sync_checks: {
    trading_thresholds: Record<string, {
      expected: number;
      actual: number;
      synced: boolean;
    }>;
    redis_channels: Record<string, {
      expected: string;
      actual: string;
      synced: boolean;
    }>;
    binance_config: Record<string, {
      expected: string;
      actual: string;
      synced: boolean;
    }>;
  };
  status: 'synced' | 'out_of_sync' | 'error';
}

export default function CentralConfigPanel() {
  const [status, setStatus] = useState<CentralConfigStatus | null>(null);
  const [serviceHealth, setServiceHealth] = useState<ServiceHealth | null>(null);
  const [configSync, setConfigSync] = useState<ConfigSync | null>(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);

  const fetchData = async () => {
    try {
      setRefreshing(true);
      
      const [statusRes, healthRes, syncRes] = await Promise.all([
        fetch('/api/v1/central-config/status'),
        fetch('/api/v1/central-config/services/health'),
        fetch('/api/v1/central-config/sync/check')
      ]);

      if (statusRes.ok) setStatus(await statusRes.json());
      if (healthRes.ok) setServiceHealth(await healthRes.json());
      if (syncRes.ok) setConfigSync(await syncRes.json());
      
    } catch (error) {
      console.error('Failed to fetch central config data:', error);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, []);

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'active':
      case 'healthy':
      case 'synced':
        return <CheckCircle className="w-4 h-4 text-green-500" />;
      case 'degraded':
      case 'out_of_sync':
        return <AlertTriangle className="w-4 h-4 text-yellow-500" />;
      default:
        return <XCircle className="w-4 h-4 text-red-500" />;
    }
  };

  const getStatusBadge = (status: string) => {
    const variant = status === 'active' || status === 'healthy' || status === 'synced' 
      ? 'default' : status === 'degraded' || status === 'out_of_sync' 
      ? 'secondary' : 'destructive';
    
    return (
      <Badge variant={variant} className="flex items-center gap-1">
        {getStatusIcon(status)}
        {status.toUpperCase()}
      </Badge>
    );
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
          <h2 className="text-2xl font-bold" style={{ color: UI_THEME.colors.text }}>
            Central Configuration
          </h2>
          <p className="text-sm" style={{ color: UI_THEME.colors.textSecondary }}>
            Merkezi sistem konfigürasyon durumu
          </p>
        </div>
        <Button 
          onClick={fetchData} 
          disabled={refreshing}
          variant="outline"
          className="flex items-center gap-2"
        >
          <RefreshCw className={`w-4 h-4 ${refreshing ? 'animate-spin' : ''}`} />
          Refresh
        </Button>
      </div>

      {/* Status Overview */}
      {status && (
        <Card style={{ backgroundColor: UI_THEME.colors.surface }}>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Settings className="w-5 h-5" />
              System Status
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
              <div>
                <p className="text-sm font-medium" style={{ color: UI_THEME.colors.textSecondary }}>
                  Config Status
                </p>
                {getStatusBadge(status.status)}
              </div>
              <div>
                <p className="text-sm font-medium" style={{ color: UI_THEME.colors.textSecondary }}>
                  System Version
                </p>
                <p className="font-mono text-sm" style={{ color: UI_THEME.colors.text }}>
                  {status.system_version}
                </p>
              </div>
              <div>
                <p className="text-sm font-medium" style={{ color: UI_THEME.colors.textSecondary }}>
                  Services Count
                </p>
                <p className="font-mono text-sm" style={{ color: UI_THEME.colors.text }}>
                  {status.services_count}
                </p>
              </div>
              <div>
                <p className="text-sm font-medium" style={{ color: UI_THEME.colors.textSecondary }}>
                  Central Config
                </p>
                {getStatusBadge(status.central_config_loaded ? 'active' : 'fallback')}
              </div>
            </div>
          </CardContent>
        </Card>
      )}

      <Tabs defaultValue="services" className="w-full">
        <TabsList className="grid w-full grid-cols-3">
          <TabsTrigger value="services">Services</TabsTrigger>
          <TabsTrigger value="sync">Sync Status</TabsTrigger>
          <TabsTrigger value="config">Configuration</TabsTrigger>
        </TabsList>

        {/* Services Tab */}
        <TabsContent value="services">
          {serviceHealth && (
            <Card style={{ backgroundColor: UI_THEME.colors.surface }}>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Server className="w-5 h-5" />
                  Service Health
                  {getStatusBadge(serviceHealth.overall_status)}
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  {Object.entries(serviceHealth.services).map(([name, service]) => (
                    <div 
                      key={name}
                      className="flex items-center justify-between p-3 rounded-lg"
                      style={{ backgroundColor: UI_THEME.colors.background }}
                    >
                      <div>
                        <h4 className="font-medium" style={{ color: UI_THEME.colors.text }}>
                          {name}
                        </h4>
                        <p className="text-sm font-mono" style={{ color: UI_THEME.colors.textSecondary }}>
                          {service.internal_url}
                        </p>
                      </div>
                      <div className="flex items-center gap-2">
                        <Badge variant="outline">
                          Port {service.port}
                        </Badge>
                        {getStatusBadge(service.config_status)}
                      </div>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>
          )}
        </TabsContent>

        {/* Sync Status Tab */}
        <TabsContent value="sync">
          {configSync && (
            <div className="space-y-4">
              <Card style={{ backgroundColor: UI_THEME.colors.surface }}>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <Database className="w-5 h-5" />
                    Configuration Sync
                    {getStatusBadge(configSync.status)}
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="space-y-6">
                    {/* Trading Thresholds */}
                    <div>
                      <h4 className="font-medium mb-2" style={{ color: UI_THEME.colors.text }}>
                        Trading Thresholds
                      </h4>
                      <div className="space-y-2">
                        {Object.entries(configSync.sync_checks.trading_thresholds).map(([key, check]) => (
                          <div key={key} className="flex items-center justify-between">
                            <span className="text-sm" style={{ color: UI_THEME.colors.textSecondary }}>
                              {key.replace('_', ' ')}
                            </span>
                            <div className="flex items-center gap-2">
                              <span className="font-mono text-sm" style={{ color: UI_THEME.colors.text }}>
                                {check.actual}
                              </span>
                              {check.synced ? (
                                <CheckCircle className="w-4 h-4 text-green-500" />
                              ) : (
                                <XCircle className="w-4 h-4 text-red-500" />
                              )}
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>

                    {/* Redis Channels */}
                    <div>
                      <h4 className="font-medium mb-2" style={{ color: UI_THEME.colors.text }}>
                        Redis Channels
                      </h4>
                      <div className="space-y-2">
                        {Object.entries(configSync.sync_checks.redis_channels).map(([key, check]) => (
                          <div key={key} className="flex items-center justify-between">
                            <span className="text-sm" style={{ color: UI_THEME.colors.textSecondary }}>
                              {key}
                            </span>
                            <div className="flex items-center gap-2">
                              <span className="font-mono text-sm" style={{ color: UI_THEME.colors.text }}>
                                {check.actual}
                              </span>
                              {check.synced ? (
                                <CheckCircle className="w-4 h-4 text-green-500" />
                              ) : (
                                <XCircle className="w-4 h-4 text-red-500" />
                              )}
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  </div>
                </CardContent>
              </Card>
            </div>
          )}
        </TabsContent>

        {/* Configuration Tab */}
        <TabsContent value="config">
          <Card style={{ backgroundColor: UI_THEME.colors.surface }}>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Wifi className="w-5 h-5" />
                Configuration Details
              </CardTitle>
            </CardHeader>
            <CardContent>
              {status && (
                <div className="space-y-4">
                  <div>
                    <h4 className="font-medium mb-2" style={{ color: UI_THEME.colors.text }}>
                      Registered Services
                    </h4>
                    <div className="grid grid-cols-2 md:grid-cols-3 gap-2">
                      {status.services.map((service) => (
                        <Badge key={service} variant="outline">
                          {service}
                        </Badge>
                      ))}
                    </div>
                  </div>
                </div>
              )}
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  );
}