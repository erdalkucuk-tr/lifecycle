"use client";

import { useParams } from "next/navigation";
import TradingTerminalPage from "../../trade/terminal/page";

// We reuse the TradingTerminalPage but can later specialize it based on bot ID
export default function BotSpecificPage() {
    const params = useParams();
    const botId = params.id as string;

    return <TradingTerminalPage />;
}
