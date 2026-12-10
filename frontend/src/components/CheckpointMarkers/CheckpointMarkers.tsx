import { memo } from 'react'
import { CircleMarker, Popup } from 'react-leaflet'

import type { Checkpoint } from '../../types/trip'
import { riskColor } from '../../utils/risk'
import { CheckpointDetails } from '../CheckpointDetails'

interface CheckpointMarkersProps {
  checkpoints: Checkpoint[]
}

function CheckpointMarkersComponent({ checkpoints }: CheckpointMarkersProps) {
  return checkpoints.map((checkpoint) => (
    <CircleMarker
      key={checkpoint.mile}
      center={[checkpoint.lat, checkpoint.lon]}
      radius={6}
      pathOptions={{ color: '#ffffff', weight: 2, fillColor: riskColor(checkpoint.riskLevel), fillOpacity: 1 }}
    >
      <Popup>
        <CheckpointDetails checkpoint={checkpoint} />
      </Popup>
    </CircleMarker>
  ))
}

export const CheckpointMarkers = memo(CheckpointMarkersComponent)
