import React from "react";
import {StatusPill} from "@/app/components/ui";

type OrderStatus = 'completed' | 'new' | 'archived';

const statusMap: Record<OrderStatus, { text: string, variant: 'info' | 'success' | 'neutral' }> = {
    'new': {text: 'В роботі', variant: 'info'},
    'completed': {text: 'Виконане', variant: 'success'},
    'archived': {text: 'Архів', variant: 'neutral'},
}

interface StatusCellProps {
    status: OrderStatus;
    orderNumber: number | string;
    isLoading: boolean;
    onClick: () => void;
}

export const StatusCell = ({status, orderNumber, isLoading, onClick}: StatusCellProps) => {
    const {text, variant} = statusMap[status] ?? {text: status, variant: 'neutral' as const};

    const handleClick = (e: React.MouseEvent) => {
        // the row toggles on click: the pill must not
        e.stopPropagation();
        onClick();
    };

    if (status === 'new') {
        return <StatusPill
            variant={variant}
            aria-label={`Позначити замовлення №${orderNumber} виконаним`}
            aria-busy={isLoading}
            disabled={isLoading}
            onClick={handleClick}
        >
            {text}
        </StatusPill>
    }

    return <StatusPill variant={variant}>{text}</StatusPill>
}
