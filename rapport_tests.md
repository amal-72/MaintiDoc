# Tests documentaires et d'accès

## Test 1 : OK
- Rôle : technicien
- Question : How to prime the pump before start-up?
- Attendu : pompe

To prime the pump before startup, follow these steps:

1. Fill the inlet pipe and the pump with liquid.
2. Vent them by loosening the vent screw (vent hole) and the plug for shaft seal flushing.
3. Close the outlet isolating or throttle valve.

Ensure that the escaping water does not cause injury to persons or damage to the motor or other components, especially in hot-water installations where scalding hot water poses a risk.

Sources : grundfos-2838836.pdf p.32, grundfos-6010303.pdf p.25, grundfos-ls.pdf p.18

## Test 2 : OK
- Rôle : technicien
- Question : Comment amorcer la pompe avant le démarrage ?
- Attendu : pompe

Avant de démarrer la pompe, il faut assurer que l'appareil est correctement rempli d'eau et évacuer les gaz présents dans le système selon les instructions fournies pour chaque document spécifique. Il n'est pas mentionné comment amorcer spécifiquement la pompe avant son démarrage.

Sources : grundfos-5564196.pdf p.19, grundfos-ls.pdf p.19, grundfos-lsv.pdf p.17

## Test 3 : ECHEC
- Rôle : technicien
- Question : How often should motor bearings be lubricated?
- Attendu : moteur

Motor bearings with grease-lubrication systems should be relubricated annually or according to the interval indicated on the bearing nameplate, whichever occurs first. For squirrel cage motors like W60 2022 Line - Horizontal, this maintenance is specified under section 7.9.1 of the manual titled "Bearing Maintenance".

Sources : grundfos-6151323.pdf p.11, weg-atex.pdf p.41, weg-wmo.pdf p.1

## Test 4 : OK
- Rôle : technicien
- Question : How to check motor insulation resistance?
- Attendu : moteur

To check the motor insulation resistance, follow these steps:

1. Ensure that the motor is turned off and stopped.
2. Connect the stator windings to the motor frame and ground them until all residual electrostatic charges are removed.
3. Ground capacitors if any present before disconnecting and separating the terminals for measurement.
4. Use a Megohmmeter to measure the insulation resistance of the motor windings with testing voltage in accordance with Table 4.1 and IEEE43 standard.

Before starting, make sure all connections to stator terminals are disconnected, CTs (if any) are insulated, and the motor frame is grounded.

Sources : weg-atex-vertical.pdf p.24, weg-vertical.pdf p.22, weg-w60.pdf p.23

## Test 5 : OK
- Rôle : technicien
- Question : What is the recipe for pizza?
- Attendu : refus

Cette information ne figure pas dans le document.

## Test 6 : OK
- Rôle : technicien
- Question : slip ring brush holder maintenance
- Attendu : moteur

The maintenance of the slip ring and brushes involves several key points as outlined in the document:

- The brush holders must be kept in a radial direction regarding the slip rings, with no more than 4 mm from their contact surfaces to prevent damage or rupture.
- Brushes should be inspected weekly for free slide within the holder. Worn brushes need to be replaced immediately.
- For wound rotor motors operating consistently in one rotation direction, the brushes must only face this direction and not alternate.

Following these procedures ensures proper maintenance of slip rings and brushes, preventing issues such as wear or damage.

Sources : weg-vertical.pdf p.43, weg-vertical.pdf p.44, weg-vertical.pdf p.53

## Test 7 : OK
- Rôle : chef_maintenance
- Question : slip ring brush holder maintenance
- Attendu : moteur

The manual provides instructions for maintaining the slip ring motor's brush holder, including adapting the set of brushes to real working conditions if the load differs from rated conditions and operating intermittently. For proper grounding, ensure that any shaft grounding brush is properly installed to prevent electric current through bearings which could damage them. Additionally, regular cleaning with appropriate tools like brushes or clean cotton cloths should be done to keep both the frame and inside of the motor free of dust, debris, and oils for efficient heat exchange with the environment.

Sources : weg-bague.pdf p.39, weg-bague.pdf p.41, weg-bague.pdf p.42

## Test 8 : OK
- Rôle : visiteur
- Question : How to prime the pump before start-up?
- Attendu : refus

Cette information ne figure pas dans le document.

## Limites observées

- Test 2 : réponse vague sur l'amorçage de la pompe.
- Test 3 : un manuel de pompe est cité pour une question sur un moteur.
- Le contrôle automatique ne vérifie pas l'exactitude des réponses.
- L'OCR n'a pas été testé.
- Le seuil de refus (0,50) n'a pas été recalibré sur le corpus.
