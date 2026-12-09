import Link from "next/link";
import ROUTES from "@/config/routes";

export default function Custom404() {
    return (
        <div className={'not-found-page'}>
            <h1>404</h1>
            <p>Схоже, такої сторінки немає</p>
            <Link href={ROUTES.ORDERS}>Повернутися до застосунку</Link>
        </div>
    );
}
