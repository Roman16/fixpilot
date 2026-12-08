import React from "react";
import {StatusPill} from "@/app/components/ui";
import {PaymentStatus} from "@/types/order";

export const paymentMap: Record<PaymentStatus, { text: string, variant: 'danger' | 'warning' | 'success' }> = {
    unpaid: {text: 'Не оплачено', variant: 'danger'},
    partial: {text: 'Частково', variant: 'warning'},
    paid: {text: 'Оплачено', variant: 'success'},
};

interface PaymentCellProps {
    status?: PaymentStatus;
    orderNumber: number | string;
    onClick: () => void;
}

export const PaymentCell = ({status = 'unpaid', orderNumber, onClick}: PaymentCellProps) => {
    const {text, variant} = paymentMap[status];

    return <StatusPill
        variant={variant}
        aria-label={`${text}. Оплата замовлення №${orderNumber}`}
        onClick={(e) => {
            // the row toggles on click: the pill must not
            e.stopPropagation();
            onClick();
        }}
    >
        {text}
    </StatusPill>
}
