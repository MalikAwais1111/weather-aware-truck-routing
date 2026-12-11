import type { ReactNode } from 'react'

import styles from './StatusMessage.module.css'

interface StatusMessageProps {
  tone?: 'info' | 'error'
  children: ReactNode
}

export function StatusMessage({ tone = 'info', children }: StatusMessageProps) {
  return (
    <div className={`${styles.message} ${styles[tone]}`} role={tone === 'error' ? 'alert' : 'status'}>
      {children}
    </div>
  )
}
