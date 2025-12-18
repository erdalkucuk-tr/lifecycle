import { useEffect } from 'react';
import { useAuth } from '@/providers/AuthProvider';

interface TourStep {
    element: string;
    title: string;
    description: string;
    position?: 'top' | 'bottom' | 'left' | 'right';
}

const dashboardTour: TourStep[] = [
    {
        element: '#market-type-selector',
        title: '🎯 Market Type',
        description: 'Spot veya Futures piyasası arasında geçiş yapın.',
        position: 'bottom'
    },
    {
        element: '#trading-mode-selector',
        title: '🤖 Trading Mode',
        description: 'Otomatik (Bot) veya Manuel ticaret modunu seçin.',
        position: 'bottom'
    },
    {
        element: '#bot-control',
        title: '⚡ Bot Control',
        description: 'Trading botunuzu buradan başlatın veya durdurun.',
        position: 'left'
    },
    {
        element: '#chart-area',
        title: '📊 Price Chart',
        description: 'Fiyat hareketlerini TradingView chart ile takip edin.',
        position: 'top'
    },
    {
        element: '#coin-selector',
        title: '💰 Coin Selection',
        description: 'İşlem yapmak istediğiniz coin\'i seçin.',
        position: 'bottom'
    },
    {
        element: '#trading-panel',
        title: '💼 Trading Panel',
        description: 'Manuel işlemlerinizi buradan yapın.',
        position: 'left'
    },
    {
        element: '#positions-grid',
        title: '📈 Positions & Orders',
        description: 'Açık pozisyonlarınızı ve emirlerinizi görüntüleyin.',
        position: 'top'
    },
    {
        element: '#ai-chat-button',
        title: '✨ AI Assistant',
        description: 'AI asistanınızla sohbet edin ve yardım alın.',
        position: 'left'
    },
    {
        element: '#settings-button',
        title: '⚙️ Bot Settings',
        description: 'Bot ayarlarınızı buradan yapılandırın.',
        position: 'bottom'
    }
];

export default function GuidedTour() {
    const { user } = useAuth();

    useEffect(() => {
        // Check if user has seen the tour
        const hasSeenTour = localStorage.getItem(`tour_completed_${user?.id}`);

        if (!hasSeenTour && user) {
            // Wait for DOM to be ready
            setTimeout(() => {
                startTour();
            }, 1000);
        }
    }, [user]);

    const startTour = () => {
        let currentStep = 0;

        const showStep = (stepIndex: number) => {
            if (stepIndex >= dashboardTour.length) {
                completeTour();
                return;
            }

            const step = dashboardTour[stepIndex];
            const element = document.querySelector(step.element);

            if (!element) {
                // Skip if element not found
                showStep(stepIndex + 1);
                return;
            }

            // Create overlay
            const overlay = document.createElement('div');
            overlay.id = 'tour-overlay';
            overlay.className = 'fixed inset-0 bg-black/70 z-[9998] transition-opacity';
            document.body.appendChild(overlay);

            // Highlight element
            const rect = element.getBoundingClientRect();
            const highlight = document.createElement('div');
            highlight.id = 'tour-highlight';
            highlight.className = 'fixed z-[9999] pointer-events-none';
            highlight.style.cssText = `
        top: ${rect.top - 4}px;
        left: ${rect.left - 4}px;
        width: ${rect.width + 8}px;
        height: ${rect.height + 8}px;
        border: 3px solid #FCD535;
        border-radius: 8px;
        box-shadow: 0 0 0 9999px rgba(0, 0, 0, 0.7), 0 0 20px #FCD535;
      `;
            document.body.appendChild(highlight);

            // Create popover
            const popover = document.createElement('div');
            popover.id = 'tour-popover';
            popover.className = 'fixed z-[10000] bg-[#1a1d29] border border-gray-700 rounded-xl shadow-2xl p-6 max-w-sm';

            // Position popover
            const position = step.position || 'bottom';
            let top = 0, left = 0;

            switch (position) {
                case 'bottom':
                    top = rect.bottom + 16;
                    left = rect.left + rect.width / 2;
                    popover.style.transform = 'translateX(-50%)';
                    break;
                case 'top':
                    top = rect.top - 16;
                    left = rect.left + rect.width / 2;
                    popover.style.transform = 'translate(-50%, -100%)';
                    break;
                case 'left':
                    top = rect.top + rect.height / 2;
                    left = rect.left - 16;
                    popover.style.transform = 'translate(-100%, -50%)';
                    break;
                case 'right':
                    top = rect.top + rect.height / 2;
                    left = rect.right + 16;
                    popover.style.transform = 'translateY(-50%)';
                    break;
            }

            popover.style.top = `${top}px`;
            popover.style.left = `${left}px`;

            popover.innerHTML = `
        <div class="mb-4">
          <h3 class="text-xl font-bold text-white mb-2">${step.title}</h3>
          <p class="text-gray-400">${step.description}</p>
        </div>
        <div class="flex items-center justify-between">
          <div class="text-sm text-gray-500">
            ${stepIndex + 1} / ${dashboardTour.length}
          </div>
          <div class="flex gap-2">
            <button id="tour-skip" class="px-4 py-2 text-gray-400 hover:text-white transition-colors">
              Skip Tour
            </button>
            ${stepIndex > 0 ? `
              <button id="tour-prev" class="px-4 py-2 bg-gray-700 hover:bg-gray-600 text-white rounded-lg transition-colors">
                Previous
              </button>
            ` : ''}
            <button id="tour-next" class="px-4 py-2 bg-binance-yellow text-black rounded-lg hover:bg-yellow-400 transition-colors font-semibold">
              ${stepIndex === dashboardTour.length - 1 ? 'Finish' : 'Next'}
            </button>
          </div>
        </div>
      `;

            document.body.appendChild(popover);

            // Event listeners
            document.getElementById('tour-next')?.addEventListener('click', () => {
                cleanupTour();
                showStep(stepIndex + 1);
            });

            document.getElementById('tour-prev')?.addEventListener('click', () => {
                cleanupTour();
                showStep(stepIndex - 1);
            });

            document.getElementById('tour-skip')?.addEventListener('click', () => {
                cleanupTour();
                completeTour();
            });

            overlay.addEventListener('click', () => {
                cleanupTour();
                completeTour();
            });
        };

        showStep(0);
    };

    const cleanupTour = () => {
        document.getElementById('tour-overlay')?.remove();
        document.getElementById('tour-highlight')?.remove();
        document.getElementById('tour-popover')?.remove();
    };

    const completeTour = () => {
        cleanupTour();
        if (user) {
            localStorage.setItem(`tour_completed_${user.id}`, 'true');
        }
    };

    // Manual tour trigger
    useEffect(() => {
        (window as any).startDashboardTour = startTour;
    }, []);

    return null;
}
