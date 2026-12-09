import {IPayout} from "@/types/payout";
import {FC} from "react";
import dayjs from "dayjs";
import styles from "../employees.module.scss"
import {Price} from "@/app/components/ui/Price/Price";

interface PayoutsProps {
    id?: string;
    payouts?: IPayout[];
    isOpen?: boolean;
}

export const Payouts: FC<PayoutsProps> = ({id, payouts = [], isOpen = true}) => {
    return (<div id={id} className={styles.payoutsList} aria-hidden={!isOpen}>
            {payouts.length === 0 && <p>Історія порожня</p>}

            {payouts.map((i, idx) => <div key={i.id ?? idx}>
                {dayjs(i.createdAt).format('DD.MM.YYYY HH:mm')}

                <Price value={i.totalCommission}/>
            </div>)}
        </div>
    );
}
