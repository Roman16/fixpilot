import {IOrder} from "@/types/order";
import styles from "../orders.module.scss";
import {Package, Wrench} from "lucide-react";
import {Price} from "@/app/components/ui/Price/Price";


export const OrderDetails = ({order}: { order: IOrder }) => {
    return (<div className={styles.orderDetails}>
        <div className={styles.listGroup}>
            <h4><Wrench aria-hidden="true"/>Виконані роботи</h4>

            <div className={styles.list}>
                <div className={styles.headerRow}>
                    <div>Опис</div>
                    <div>Ціна</div>
                </div>
                {order.works.map((work, i) => <div key={i} className={styles.listRow}>
                    <div>{work.name}</div>
                    <div>{work.price} ₴</div>
                </div>)}

                <div className={styles.totalRow}>
                    <div>Всього за роботи:</div>
                    <div>{order.works.reduce((acc, work) => acc + (work?.price || 0), 0)} ₴</div>
                </div>
            </div>
        </div>

        <div className={styles.listGroup}>
            <h4><Package aria-hidden="true"/> Матеріали</h4>

            <div className={styles.list}>
                <div className={styles.headerRow}>
                    <div>Опис</div>
                    <div>К-сть</div>
                    <div>Ціна</div>
                </div>

                {order.materials.map((m, i) => <div key={i} className={styles.listRow}>
                    <div>{m.name}</div>
                    <div>{m.count}</div>
                    <div> <Price value={(m.price ?? 0) * (m.count ?? 1)} /></div>
                </div>)}

                <div className={styles.totalRow}>
                    <div>Всього за матеріали:</div>
                    <div>{order.materials.reduce((acc, work) => acc + ((work?.price || 0) * (work?.count || 1)), 0)} ₴</div>
                </div>
            </div>
        </div>

    </div>)
}