'use client';

import {KeyboardEvent, useRef, useState} from "react";
import {ProfileForm} from "@/app/components/forms/ProfileForm/ProfileForm";
import {ServiceTemplatesSettingsForm} from "@/app/components/forms/ServiceTemplatesSettingsForm/ServiceTemplatesSettingsForm";
import styles from "./settings.module.scss";
import clsx from "clsx";

type Tab = 'profile' | 'templates';

const tabs: {id: Tab; label: string}[] = [
    {id: 'profile', label: 'Профіль'},
    {id: 'templates', label: 'Шаблони робіт'},
];

export default function SettingsPage() {
    const [activeTab, setActiveTab] = useState<Tab>('profile');
    const tabRefs = useRef<Record<string, HTMLButtonElement | null>>({});

    const selectTab = (index: number) => {
        const next = tabs[(index + tabs.length) % tabs.length];
        setActiveTab(next.id);
        tabRefs.current[next.id]?.focus();
    };

    const handleKeyDown = (e: KeyboardEvent<HTMLButtonElement>, index: number) => {
        switch (e.key) {
            case 'ArrowRight':
                e.preventDefault();
                selectTab(index + 1);
                break;
            case 'ArrowLeft':
                e.preventDefault();
                selectTab(index - 1);
                break;
            case 'Home':
                e.preventDefault();
                selectTab(0);
                break;
            case 'End':
                e.preventDefault();
                selectTab(tabs.length - 1);
                break;
        }
    };

    return (
        <div className={styles.page}>
            <div className={styles.tabs} role="tablist" aria-label="Налаштування">
                {tabs.map((tab, index) => (
                    <button
                        key={tab.id}
                        ref={(el) => {
                            tabRefs.current[tab.id] = el;
                        }}
                        type="button"
                        role="tab"
                        id={`tab-${tab.id}`}
                        aria-selected={activeTab === tab.id}
                        aria-controls={`panel-${tab.id}`}
                        tabIndex={activeTab === tab.id ? 0 : -1}
                        className={clsx(styles.tab, {[styles.active]: activeTab === tab.id})}
                        onClick={() => setActiveTab(tab.id)}
                        onKeyDown={(e) => handleKeyDown(e, index)}
                    >
                        {tab.label}
                    </button>
                ))}
            </div>

            <div
                className={styles.content}
                role="tabpanel"
                id={`panel-${activeTab}`}
                aria-labelledby={`tab-${activeTab}`}
            >
                {activeTab === 'profile' && <ProfileForm />}
                {activeTab === 'templates' && <ServiceTemplatesSettingsForm />}
            </div>
        </div>
    );
}
